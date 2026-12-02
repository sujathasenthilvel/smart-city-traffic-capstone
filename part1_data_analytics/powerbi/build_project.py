"""Generate an editable PBIP/PBIR project with raw-CSV Power Query preparation."""
import hashlib
import json
import logging
from pathlib import Path
import uuid

logger=logging.getLogger(__name__)
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BASE='https://developer.microsoft.com/json-schemas/fabric/'


def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2),encoding='utf-8')


def identifier(text):return hashlib.sha256(text.encode()).hexdigest()[:20]
def literal(value):return {'expr':{'Literal':{'Value':value}}}
def column(name):return {'Column':{'Expression':{'SourceRef':{'Entity':'Traffic'}},'Property':name}}
def measure(name):return {'Measure':{'Expression':{'SourceRef':{'Entity':'Traffic'}},'Property':name}}
def projection(name,is_measure=False):
    return {'field':measure(name) if is_measure else column(name),'queryRef':'Traffic.'+name,'nativeQueryRef':name}


def build():
    report=HERE/'Traffic.Report';semantic=HERE/'Traffic.SemanticModel'
    write(HERE/'Traffic.pbip',{'$schema':BASE+'pbip/pbipProperties/1.0.0/schema.json','version':'1.0',
                             'artifacts':[{'report':{'path':'Traffic.Report'}}],'settings':{'enableAutoRecovery':True}})
    write(report/'definition.pbir',{'$schema':BASE+'item/report/definitionProperties/2.0.0/schema.json','version':'4.0',
                                  'datasetReference':{'byPath':{'path':'../Traffic.SemanticModel'}}})
    write(semantic/'definition.pbism',{'$schema':BASE+'item/semanticModel/definitionProperties/1.0.0/schema.json','version':'1.0',
                                     'settings':{'qnaEnabled':False}})
    for folder,kind in [(report,'Report'),(semantic,'SemanticModel')]:
        write(folder/'.platform',{'$schema':'https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json',
               'metadata':{'type':kind,'displayName':'Traffic'},'config':{'version':'2.0','logicalId':str(uuid.uuid5(uuid.NAMESPACE_URL,str(folder)))}})
    raw_m='''let
 Source = Csv.Document(File.Contents(SourceFolder & "/Metro_Interstate_Traffic_Volume.csv"),[Delimiter=",",Columns=9,Encoding=65001,QuoteStyle=QuoteStyle.Csv]),
 Headers = Table.PromoteHeaders(Source,[PromoteAllScalars=true])
in Headers'''
    traffic_m='''let
 Source = RawTraffic,
 Types = Table.TransformColumnTypes(Source,{{"holiday",type text},{"temp",type number},{"rain_1h",type number},{"snow_1h",type number},{"clouds_all",Int64.Type},{"weather_main",type text},{"weather_description",type text},{"date_time",type datetime},{"traffic_volume",Int64.Type}},"en-US"),
 Standardised = Table.TransformColumns(Types,{{"weather_description",each Text.Lower(Text.Trim(_)),type text},{"weather_main",each Text.Proper(Text.Trim(_)),type text}}),
 Deduplicated = Table.Distinct(Standardised),
 Month = Table.AddColumn(Deduplicated,"Month",each Date.Month(DateTime.Date([date_time])),Int64.Type),
 Temperature = Table.AddColumn(Month,"ValidTemp",each if [temp]>=180 and [temp]<=330 then [temp] else null,type number),
 Rainfall = Table.AddColumn(Temperature,"ValidRain",each if [rain_1h]>=0 and [rain_1h]<=9000 then [rain_1h] else null,type number),
 MonthMedians = Table.Group(Rainfall,{"Month"},{{"TempMedian",each List.Median(List.RemoveNulls([ValidTemp])),type number},{"RainMedian",each List.Median(List.RemoveNulls([ValidRain])),type number}}),
 Merge = Table.NestedJoin(Rainfall,{"Month"},MonthMedians,{"Month"},"Medians",JoinKind.LeftOuter),
 Expand = Table.ExpandTableColumn(Merge,"Medians",{"TempMedian","RainMedian"}),
 FixedTemp = Table.AddColumn(Expand,"CleanTemp",each if [ValidTemp]=null then [TempMedian] else [ValidTemp],type number),
 FixedRain = Table.AddColumn(FixedTemp,"CleanRain",each if [ValidRain]=null then [RainMedian] else [ValidRain],type number),
 Ranking = {"Squall","Thunderstorm","Snow","Fog","Smoke","Haze","Mist","Rain","Drizzle","Clouds","Clear","Unknown"},
 Rank = Table.AddColumn(FixedRain,"WeatherRank",each let p=List.PositionOf(Ranking,[weather_main]) in if p<0 then 99 else p,Int64.Type),
 Hourly = Table.Group(Rank,{"date_time"},{{"traffic_volume",each if List.Count(List.Distinct([traffic_volume]))=1 then List.First([traffic_volume]) else error "Conflicting hourly traffic values",Int64.Type},
 {"temp",each List.Median([CleanTemp]),type number},{"rain_1h",each List.Max([CleanRain]),type number},{"snow_1h",each List.Max([snow_1h]),type number},{"clouds_all",each List.Max([clouds_all]),Int64.Type},
 {"weather_main",each Table.First(Table.Sort(_,{ {"WeatherRank",Order.Ascending},{"weather_description",Order.Ascending}}))[weather_main],type text}}),
 Date = Table.AddColumn(Hourly,"Date",each DateTime.Date([date_time]),type date),
 Year = Table.AddColumn(Date,"Year",each Date.Year([Date]),Int64.Type),
 Hour = Table.AddColumn(Year,"Hour",each Time.Hour(DateTime.Time([date_time])),Int64.Type),
 Celsius = Table.AddColumn(Hour,"Temperature Celsius",each [temp]-273.15,type number),
 Category = Table.AddColumn(Celsius,"Traffic Category",each if [traffic_volume]<4500 then "Low" else if [traffic_volume]<=5500 then "Medium" else "High",type text)
in Category'''
    quality_m='''let
 Source=RawTraffic,
 Names=Table.ColumnNames(Source),
 Missing=Table.FromRecords(List.Transform(Names,(n)=>[Column=n,Missing=List.Count(List.Select(Table.Column(Source,n),(v)=>v=null or Text.Trim(Text.From(v))="")),RawRows=Table.RowCount(Source),RawColumns=Table.ColumnCount(Source)]))
in Missing'''
    columns=[('date_time','dateTime'),('traffic_volume','int64'),('temp','double'),('rain_1h','double'),('snow_1h','double'),
             ('clouds_all','int64'),('weather_main','string'),('Date','dateTime'),('Year','int64'),('Hour','int64'),
             ('Temperature Celsius','double'),('Traffic Category','string')]
    measures={'Total Hours Analysed':'COUNTROWS(Traffic)','Average Traffic':'AVERAGE(Traffic[traffic_volume])',
              'Average Temperature':'AVERAGE(Traffic[Temperature Celsius])',
              'Highest Weather Mean':'MAXX(ALLSELECTED(Traffic[weather_main]),CALCULATE([Average Traffic]))',
              'Lowest Weather Mean':'MINX(ALLSELECTED(Traffic[weather_main]),CALCULATE([Average Traffic]))',
              'Weather Difference':'[Highest Weather Mean]-[Lowest Weather Mean]'}
    table={'name':'Traffic','columns':[{'name':name,'dataType':typ,'sourceColumn':name,'summarizeBy':'none'} for name,typ in columns],
           'measures':[{'name':name,'expression':expression,'formatString':'#,0' if name=='Total Hours Analysed' else '#,0.00'} for name,expression in measures.items()],
           'partitions':[{'name':'Traffic','mode':'import','source':{'type':'m','expression':traffic_m.splitlines()}}]}
    quality={'name':'Data Quality','columns':[{'name':name,'dataType':typ,'sourceColumn':name} for name,typ in
              [('Column','string'),('Missing','int64'),('RawRows','int64'),('RawColumns','int64')]],
              'partitions':[{'name':'Data Quality','mode':'import','source':{'type':'m','expression':quality_m.splitlines()}}]}
    model={'name':'Traffic','compatibilityLevel':1600,'model':{'culture':'en-US','defaultPowerBIDataSourceVersion':'powerBI_V3',
            'expressions':[{'name':'SourceFolder','kind':'m','expression':json.dumps(ROOT.as_posix())+' meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]'},
                           {'name':'RawTraffic','kind':'m','expression':raw_m.splitlines()}],
            'tables':[table,quality]}}
    write(semantic/'model.bim',model)
    (HERE/'PowerQuery.m').write_text(traffic_m,encoding='utf-8')
    definition=report/'definition'
    write(definition/'version.json',{'$schema':BASE+'item/report/definition/versionMetadata/1.0.0/schema.json','version':'2.0.0'})
    write(definition/'report.json',{'$schema':BASE+'item/report/definition/report/3.3.0/schema.json',
           'themeCollection':{},'settings':{'useStylableVisualContainerHeader':True,'exportDataMode':'AllowSummarized'}})
    page_names=[]
    def page(key,title):
        name=identifier(key);page_names.append(name)
        folder=definition/'pages'/name
        write(folder/'page.json',{'$schema':BASE+'item/report/definition/page/2.1.0/schema.json','name':name,
              'displayName':title,'displayOption':'FitToPage','height':900,'width':1440})
        return folder
    def visual(folder,key,kind,roles,x,y,w,h,title,year=None):
        name=identifier(key)
        body={'$schema':BASE+'item/report/definition/visualContainer/2.9.0/schema.json','name':name,
              'position':{'x':x,'y':y,'z':1,'height':h,'width':w,'tabOrder':1},
              'visual':{'visualType':kind,'query':{'queryState':{role:{'projections':values} for role,values in roles.items()}},
                        'visualContainerObjects':{'title':[{'properties':{'show':literal('true'),'text':literal("'"+title+"'")}}]}}}
        if kind=='slicer':
            body['visual']['objects']={'data':[{'properties':{'mode':literal("'Between'" if key=='hour' else "'Dropdown'")}}]}
        if year:
            body['filterConfig']={'filters':[{'name':'Filter'+identifier(key+'year')+'abcd','field':column('Year'),'type':'Categorical','howCreated':'User',
                'filter':{'Version':2,'From':[{'Name':'t','Entity':'Traffic','Type':0}],
                          'Where':[{'Condition':{'In':{'Expressions':[{'Column':{'Expression':{'SourceRef':{'Source':'t'}},'Property':'Year'}}],
                              'Values':[[{'Literal':{'Value':str(v)+'L'}}] for v in year]}}}]}}]}
        write(folder/'visuals'/name/'visual.json',body)
    p=page('overview','Traffic intelligence')
    for i,name in enumerate(['Total Hours Analysed','Average Traffic','Average Temperature']):
        visual(p,name,'cardVisual',{'Data':[projection(name,True)]},20+i*330,10,310,120,name)
    for i,(key,name) in enumerate([('hour','Hour'),('weather','weather_main'),('category','Traffic Category')]):
        visual(p,key,'slicer',{'Values':[projection(name)]},20+i*450,140,420,100,name)
    visual(p,'daily','lineChart',{'Category':[projection('Date')],'Y':[projection('Average Traffic',True)]},20,260,900,290,'Daily average traffic 2015 to 2017',year=[2015,2016,2017])
    visual(p,'hourly2017','clusteredColumnChart',{'Category':[projection('Hour')],'Y':[projection('Average Traffic',True)]},940,260,480,290,'Average traffic by hour 2017',year=[2017])
    visual(p,'weatherchart','clusteredBarChart',{'Category':[projection('weather_main')],'Y':[projection('Average Traffic',True)]},20,570,600,300,'Average traffic by weather')
    def aggregate(name):
        return {'field':{'Aggregation':{'Expression':column(name),'Function':1}},'queryRef':'Avg(Traffic.'+name+')','nativeQueryRef':name}
    visual(p,'scatter','scatterChart',{'Category':[projection('date_time')],'X':[aggregate('Temperature Celsius')],
                                    'Y':[aggregate('traffic_volume')]},640,570,780,300,'Temperature and traffic by observed hour')
    p=page('quality','Quality and weather comparison')
    for i,name in enumerate(['Highest Weather Mean','Lowest Weather Mean','Weather Difference']):
        visual(p,'quality'+name,'cardVisual',{'Data':[projection(name,True)]},20+i*450,20,420,140,name)
    for name in ['weather_main','Traffic Category']:
        visual(p,'q'+name,'slicer',{'Values':[projection(name)]},20 if name=='weather_main' else 500,180,440,100,name)
    quality_projections=[{'field':{'Column':{'Expression':{'SourceRef':{'Entity':'Data Quality'}},'Property':name}},
                        'queryRef':'Data Quality.'+name,'nativeQueryRef':name} for name in ['Column','Missing','RawRows','RawColumns']]
    visual(p,'qualitytable','tableEx',{'Values':quality_projections},20,310,1360,500,'Raw CSV dimensions and missing values')
    write(definition/'pages/pages.json',{'$schema':BASE+'item/report/definition/pagesMetadata/1.1.0/schema.json',
                                      'pageOrder':page_names,'activePageName':page_names[0]})
    logger.info('Created PBIP, semantic model, 2 report pages and %s visuals',len(list((report/'definition/pages').rglob('visual.json'))))


if __name__=='__main__':
    import sys
    sys.path.insert(0,str(ROOT/'capstone_part2'))
    from pipeline import configure_logging
    configure_logging(HERE/'build.log')
    build()
