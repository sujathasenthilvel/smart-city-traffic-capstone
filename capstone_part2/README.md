# Python traffic processing

Run `python capstone_part2/pipeline.py` from the project root. The original CSV is unchanged. Outputs separate cleaned weather observations, unique hourly traffic, descriptive features and an audit. Repeated weather labels never multiply a traffic count. Invalid target values are removed; weather errors receive same-calendar-month median repair.

`pipeline.log` records timestamp, level, module and message. Handlers are configured only by entry points. INFO reports milestones, WARNING records repairs with counts and reasons, ERROR reports failures, and DEBUG shows intermediate thresholds when `--debug` is enabled. Library modules use named loggers. Descriptive full-data transformations are not model preprocessing; ML must learn its own imputers, scalers and quartiles using training observations only.
