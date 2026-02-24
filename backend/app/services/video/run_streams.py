from app.services.video.stream_manager import StreamManager


def main() -> None:
    manager = StreamManager()
    manager.start_all()
    manager.monitor()


if __name__ == "__main__":
    main()
