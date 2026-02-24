import argparse
import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox

import requests


@dataclass
class StationView:
    station_id: int
    name: str
    status: str
    running: bool
    last_seen_time: str | None
    last_checkin_time: str | None


class SimulatorApi:
    def __init__(self, base_url: str, timeout: float = 15.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.token: str | None = None
        self.session = requests.Session()
        # Do not inherit system proxy settings for localhost APIs.
        self.session.trust_env = False

    def login(self, employee_id: str, password: str) -> None:
        last_error: Exception | None = None
        for _ in range(3):
            try:
                response = self.session.post(
                    f"{self.base_url}/auth/login",
                    json={"employee_id": employee_id, "password": password},
                    timeout=self.timeout,
                )
                response.raise_for_status()
                token = response.json().get("access_token")
                if not token:
                    raise RuntimeError("Login succeeded but token is missing.")
                self.token = token
                self.session.headers.update({"Authorization": f"Bearer {token}"})
                return
            except Exception as exc:
                last_error = exc
        raise RuntimeError(
            "Cannot login to backend API. Ensure backend is running at "
            f"{self.base_url} and admin credentials are valid."
        ) from last_error

    def bootstrap(self, count: int) -> dict:
        response = self.session.post(
            f"{self.base_url}/sim/bootstrap",
            params={"count": count},
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json()

    def start_stream(self, station_id: int) -> dict:
        response = self.session.post(
            f"{self.base_url}/sim/stations/{station_id}/start",
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json()

    def stop_stream(self, station_id: int) -> dict:
        response = self.session.post(
            f"{self.base_url}/sim/stations/{station_id}/stop",
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json()

    def heartbeat(self, station_id: int) -> dict:
        response = self.session.post(
            f"{self.base_url}/sim/stations/{station_id}/heartbeat",
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json()

    def flash_face(self, station_id: int, user_id: int | None = None) -> dict:
        payload = {"similarity": 0.99}
        if user_id is not None:
            payload["user_id"] = user_id
        response = self.session.post(
            f"{self.base_url}/sim/stations/{station_id}/flash",
            json=payload,
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json()


class SimulatorController:
    def __init__(
        self,
        api: SimulatorApi,
        stations: list[StationView],
        heartbeat_seconds: float,
        sim_user_id: int,
        columns: int = 4,
    ) -> None:
        self.api = api
        self.stations = {station.station_id: station for station in stations}
        self.station_order = [station.station_id for station in stations]
        self.heartbeat_ms = int(max(0.5, heartbeat_seconds) * 1000)
        self.sim_user_id = sim_user_id
        self.columns = columns
        self.cards: dict[int, dict] = {}

        self.root = tk.Tk()
        self.root.title("12-Channel Stream Simulator")
        self.root.geometry("1280x860")
        self._build_ui()
        self._schedule_heartbeat()

    def _build_ui(self) -> None:
        header = tk.Frame(self.root)
        header.pack(fill="x", padx=12, pady=8)

        tk.Label(
            header,
            text="12-Channel Sim Controller",
            font=("Segoe UI", 16, "bold"),
        ).pack(side="left")

        tk.Button(header, text="Start All", command=self._start_all).pack(side="right", padx=4)
        tk.Button(header, text="Stop All", command=self._stop_all).pack(side="right", padx=4)
        tk.Button(header, text="Flash All", command=self._flash_all).pack(side="right", padx=4)

        body = tk.Frame(self.root)
        body.pack(fill="both", expand=True, padx=12, pady=8)

        for idx, station_id in enumerate(self.station_order):
            station = self.stations[station_id]
            row = idx // self.columns
            col = idx % self.columns
            card = tk.LabelFrame(
                body,
                text=station.name,
                padx=8,
                pady=8,
                font=("Segoe UI", 10, "bold"),
            )
            card.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
            body.grid_columnconfigure(col, weight=1)

            status_var = tk.StringVar(value=f"Status: {station.status}")
            seen_var = tk.StringVar(
                value=f"Last seen: {station.last_seen_time or '--'}"
            )
            checkin_var = tk.StringVar(
                value=f"Last check-in: {station.last_checkin_time or '--'}"
            )

            tk.Label(card, textvariable=status_var).pack(anchor="w")
            tk.Label(card, textvariable=seen_var).pack(anchor="w")
            tk.Label(card, textvariable=checkin_var).pack(anchor="w")

            canvas = tk.Canvas(card, width=180, height=110, bg="#0f172a", highlightthickness=0)
            canvas.pack(pady=6)
            self._draw_idle(canvas)

            actions = tk.Frame(card)
            actions.pack(fill="x")

            toggle_btn = tk.Button(
                actions,
                text="Stop" if station.running else "Start",
                command=lambda sid=station_id: self._toggle_stream(sid),
            )
            toggle_btn.pack(side="left", fill="x", expand=True, padx=2)

            flash_btn = tk.Button(
                actions,
                text="Flash Face",
                command=lambda sid=station_id: self._flash_station(sid),
            )
            flash_btn.pack(side="left", fill="x", expand=True, padx=2)

            self.cards[station_id] = {
                "status_var": status_var,
                "seen_var": seen_var,
                "checkin_var": checkin_var,
                "toggle_btn": toggle_btn,
                "canvas": canvas,
            }
            self._refresh_card(station_id)

    def _refresh_card(self, station_id: int) -> None:
        station = self.stations[station_id]
        card = self.cards[station_id]
        card["status_var"].set(f"Status: {station.status}")
        card["seen_var"].set(f"Last seen: {station.last_seen_time or '--'}")
        card["checkin_var"].set(f"Last check-in: {station.last_checkin_time or '--'}")
        card["toggle_btn"].configure(text="Stop" if station.running else "Start")

    def _draw_idle(self, canvas: tk.Canvas) -> None:
        canvas.delete("all")
        canvas.create_rectangle(0, 0, 180, 110, fill="#0f172a", outline="")
        canvas.create_text(90, 55, text="NO FACE", fill="#64748b", font=("Segoe UI", 10))

    def _draw_face(self, canvas: tk.Canvas) -> None:
        canvas.delete("all")
        canvas.create_rectangle(0, 0, 180, 110, fill="#111827", outline="")
        canvas.create_oval(55, 12, 125, 96, fill="#f5d0a9", outline="#d7a779", width=2)
        canvas.create_oval(74, 40, 84, 50, fill="#0f172a", outline="")
        canvas.create_oval(96, 40, 106, 50, fill="#0f172a", outline="")
        canvas.create_arc(73, 55, 109, 78, start=200, extent=140, style="arc", width=2)
        canvas.create_text(90, 100, text="CHECK-IN", fill="#34d399", font=("Segoe UI", 9, "bold"))

    def _station_from_api(self, payload: dict) -> StationView:
        station = payload["station"]
        status = station.get("status", "OFFLINE")
        return StationView(
            station_id=station["id"],
            name=station["name"],
            status=status,
            running=status != "OFFLINE",
            last_seen_time=station.get("last_seen_time"),
            last_checkin_time=station.get("last_checkin_time"),
        )

    def _apply_station(self, payload: dict) -> None:
        station = self._station_from_api(payload)
        self.stations[station.station_id] = station
        self._refresh_card(station.station_id)

    def _toggle_stream(self, station_id: int) -> None:
        station = self.stations[station_id]
        try:
            if station.running:
                payload = self.api.stop_stream(station_id)
            else:
                payload = self.api.start_stream(station_id)
            self._apply_station(payload)
        except Exception as exc:
            messagebox.showerror("API Error", str(exc))

    def _flash_station(self, station_id: int) -> None:
        try:
            payload = self.api.flash_face(station_id, user_id=self.sim_user_id)
            self._apply_station(payload)
            canvas = self.cards[station_id]["canvas"]
            self._draw_face(canvas)
            self.root.after(700, lambda c=canvas: self._draw_idle(c))
        except Exception as exc:
            messagebox.showerror("API Error", str(exc))

    def _start_all(self) -> None:
        for station_id in self.station_order:
            if not self.stations[station_id].running:
                self._toggle_stream(station_id)

    def _stop_all(self) -> None:
        for station_id in self.station_order:
            if self.stations[station_id].running:
                self._toggle_stream(station_id)

    def _flash_all(self) -> None:
        for station_id in self.station_order:
            self._flash_station(station_id)

    def _schedule_heartbeat(self) -> None:
        self.root.after(self.heartbeat_ms, self._heartbeat_tick)

    def _heartbeat_tick(self) -> None:
        for station_id in self.station_order:
            if not self.stations[station_id].running:
                continue
            try:
                payload = self.api.heartbeat(station_id)
                self._apply_station(payload)
            except Exception:
                pass
        self._schedule_heartbeat()

    def run(self) -> None:
        self.root.mainloop()


def _as_station_view(raw: dict) -> StationView:
    status = raw.get("status", "OFFLINE")
    return StationView(
        station_id=raw["id"],
        name=raw["name"],
        status=status,
        running=status != "OFFLINE",
        last_seen_time=raw.get("last_seen_time"),
        last_checkin_time=raw.get("last_checkin_time"),
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Local 12-channel stream simulator controller.")
    parser.add_argument("--api-base", default="http://127.0.0.1:8000/api/v1")
    parser.add_argument("--user", default="admin")
    parser.add_argument("--password", default="admin123")
    parser.add_argument("--channels", type=int, default=12)
    parser.add_argument("--heartbeat-seconds", type=float, default=2.0)
    parser.add_argument("--columns", type=int, default=4)
    parser.add_argument("--check-only", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    api = SimulatorApi(base_url=args.api_base)
    api.login(employee_id=args.user, password=args.password)

    boot = api.bootstrap(count=args.channels)
    stations = [_as_station_view(item) for item in boot.get("stations", [])]
    if not stations:
        raise RuntimeError("No simulation stations found/created.")

    if args.check_only:
        print(f"OK: login + bootstrap succeeded, stations={len(stations)}")
        return

    controller = SimulatorController(
        api=api,
        stations=stations,
        heartbeat_seconds=args.heartbeat_seconds,
        sim_user_id=int(boot["sim_user_id"]),
        columns=max(1, args.columns),
    )
    controller.run()


if __name__ == "__main__":
    main()
