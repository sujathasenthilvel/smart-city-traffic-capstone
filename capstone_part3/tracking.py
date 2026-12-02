"""Restore packaged MLflow artifacts and rebase a runtime database after relocation."""
import argparse
import hashlib
import json
import logging
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
from urllib.parse import unquote,urlparse
import zipfile
from contextlib import closing
from common import ROOT,HERE

logger=logging.getLogger(__name__)


def package_artifacts(source=None):
    """Keep immutable run artifacts in a portable, Git-friendly archive."""
    runtime=HERE/'.tracking_runtime'/'artifacts'
    source=Path(source) if source else (runtime if runtime.exists() else ROOT/'mlruns')
    paths=sorted(path for path in source.rglob('*') if path.is_file())
    if not paths:raise ValueError('No original MLflow artifacts found to package')
    archive=HERE/'tracking_artifacts.zip'
    manifest=[]
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for path in paths:
            relative=path.relative_to(source).as_posix()
            z.write(path,relative)
            manifest.append({'path':relative,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':path.stat().st_size})
    (HERE/'outputs/tracking_artifact_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    logger.info('Packaged %s artifacts into %s',len(paths),archive)
    return archive


def export_runtime():
    """After training, export updated history and artifacts with canonical placeholder URIs."""
    runtime=HERE/'.tracking_runtime'
    package_artifacts(runtime/'artifacts')
    with closing(sqlite3.connect(runtime/'mlflow.db')) as source,closing(sqlite3.connect(HERE/'mlflow.db')) as target:
        source.backup(target)
        for table,key,column in [('experiments','experiment_id','artifact_location'),('runs','run_uuid','artifact_uri'),
                                 ('logged_models','model_id','artifact_location')]:
            for identifier,uri in target.execute(f'SELECT {key},{column} FROM {table}').fetchall():
                normal=unquote(uri).replace('\\','/')
                root_uri=(runtime/'artifacts').resolve().as_uri()
                if not normal.startswith(unquote(root_uri)+'/'):
                    if table=='experiments' and str(identifier)=='0':
                        relative='0'
                    else:
                        raise ValueError('Unexpected training artifact root: '+uri)
                else:
                    relative=normal[len(unquote(root_uri))+1:]
                target.execute(f'UPDATE {table} SET {column}=? WHERE {key}=?',('file:/mlruns/'+relative,identifier))
        target.commit()
    logger.info('Exported updated portable tracking snapshot and artifacts')


def relative_artifact(uri):
    """Accept the original local file URIs only; do not dereference external URIs."""
    if not uri:return None
    normal=unquote(uri).replace('\\','/')
    marker='/mlruns/'
    if marker not in normal:raise ValueError('Unexpected artifact path in snapshot: '+uri)
    return normal.split(marker,1)[1]


def prepare(destination=None):
    """Create a relocated copy, preserving the historical snapshot unchanged."""
    target=Path(destination) if destination else HERE/'.tracking_runtime'
    target.mkdir(parents=True,exist_ok=True)
    artifacts=target/'artifacts';artifacts.mkdir(exist_ok=True)
    archive=HERE/'tracking_artifacts.zip'
    if not archive.exists():
        if (HERE/'mlflow.db').exists():
            raise ValueError('Tracking archive missing for an existing snapshot')
        logger.info('Initialising new tracking database at %s',target/'mlflow.db')
        return target/'mlflow.db'
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            resolved=(artifacts/name).resolve()
            if not resolved.is_relative_to(artifacts.resolve()):raise ValueError('Unsafe archive member')
        z.extractall(artifacts)
    for item in json.loads((HERE/'outputs/tracking_artifact_manifest.json').read_text(encoding="utf-8")):
        path=artifacts/item['path']
        if hashlib.sha256(path.read_bytes()).hexdigest()!=item['sha256']:
            raise ValueError('Artifact checksum mismatch: '+item['path'])
    database=target/'mlflow.db'
    with closing(sqlite3.connect(HERE/'mlflow.db')) as original,closing(sqlite3.connect(database)) as relocated:
        original.backup(relocated)
        mappings=[('experiments','experiment_id','artifact_location'),('runs','run_uuid','artifact_uri'),
                  ('logged_models','model_id','artifact_location'),('model_versions','rowid','source'),
                  ('model_versions','rowid','storage_location')]
        for table,key,column in mappings:
            rows=relocated.execute(f'SELECT {key},{column} FROM {table}').fetchall()
            for identifier,uri in rows:
                if not uri:continue
                relative=relative_artifact(uri)
                relocated.execute(f'UPDATE {table} SET {column}=? WHERE {key}=?',
                                  ((artifacts/relative).resolve().as_uri(),identifier))
        relocated.commit()
    logger.info('Prepared portable tracking database %s',database)
    return database


def verify_relocated(destination):
    """Resolve run and native model artifacts through MLflow in a new folder."""
    import mlflow
    database=prepare(destination)
    client=mlflow.MlflowClient(tracking_uri='sqlite:///'+database.resolve().as_posix())
    registry=json.loads((HERE/'outputs/model_registry.json').read_text(encoding="utf-8"))
    checks=[]
    for item in registry:
        run=client.get_run(item['mlflow_run_id'])
        artifact=('deep_demand_network.joblib' if item['task']=='deep_learning' else 'models/'+Path(item['path']).name)
        local=Path(mlflow.artifacts.download_artifacts(artifact_uri=run.info.artifact_uri+'/'+artifact,
                    dst_path=str(Path(destination)/'downloaded'/item['version'])))
        matches=hashlib.sha256(local.read_bytes()).hexdigest()==item['sha256']
        if not matches:raise ValueError('Downloaded model checksum mismatch')
        checks.append({'version':item['version'],'run_id':item['mlflow_run_id'],'artifact_download':'PASS','sha256_match':matches})
    with sqlite3.connect(database) as con:
        native=con.execute('SELECT artifact_location FROM logged_models WHERE status=2').fetchall()
    if not native:raise ValueError('No ready native model artifacts found to verify')
    native_checks=[]
    for (uri,) in native:
        manifest=Path(mlflow.artifacts.download_artifacts(artifact_uri=uri+'/MLmodel',
                        dst_path=str(Path(destination)/'native_checks')))
        native_checks.append({'artifact_uri':uri,'MLmodel_exists':manifest.exists()})
    result={'status':'PASS','run_artifacts':checks,'native_model_manifests_checked':len(native_checks),
            'new_root':str(Path(destination).resolve()),'original_database_preserved':True}
    (HERE/'outputs/tracking_portability.json').write_text(json.dumps(result,indent=2))
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--package',action='store_true');p.add_argument('--prepare-only',action='store_true')
    p.add_argument('--verify-relocated',type=Path);args=p.parse_args()
    if args.package:package_artifacts()
    if args.verify_relocated:verify_relocated(args.verify_relocated);return
    database=prepare()
    if not args.prepare_only:
        subprocess.run([sys.executable,'-m','mlflow','ui','--backend-store-uri','sqlite:///'+database.resolve().as_posix(),
                        '--host','127.0.0.1','--port','5000'],check=True)


if __name__=='__main__':
    sys.path.insert(0,str(ROOT/'capstone_part2'));from pipeline import configure_logging
    configure_logging(HERE/'tracking.log')
    try:main()
    except (OSError,ValueError,sqlite3.Error,subprocess.CalledProcessError):logger.exception('Tracking preparation failed');sys.exit(1)
