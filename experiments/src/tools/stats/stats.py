from common.helpers import CSVLogger


class Stats:
    def __init__(self):
        logger = CSVLogger(base_dir="/app/results", filename="test")
