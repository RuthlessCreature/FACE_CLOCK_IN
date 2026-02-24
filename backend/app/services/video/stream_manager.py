import time
from multiprocessing import Process

from app.db.models.station import Station
from app.db.session import SessionLocal
from app.services.video.stream_worker import worker_main


class StreamManager:
    def __init__(self) -> None:
        self.processes: dict[int, Process] = {}

    def start_all(self) -> None:
        db = SessionLocal()
        try:
            stations = db.query(Station).all()
            for station in stations:
                self.start_station(station.id)
        finally:
            db.close()

    def start_station(self, station_id: int) -> None:
        if station_id in self.processes and self.processes[station_id].is_alive():
            return
        process = Process(target=worker_main, args=(station_id,), daemon=True)
        process.start()
        self.processes[station_id] = process

    def monitor(self) -> None:
        while True:
            for station_id, process in list(self.processes.items()):
                if not process.is_alive():
                    self.start_station(station_id)
            time.sleep(5)
