import logging
import threading

from utils import parse_today


class ScheduleUpdate:
    """The result of one schedule fetch.

    games is None when the request failed or the API listed no games.
    """

    def __init__(self, date, games):
        self.date = date
        self.games = games


class DataUpdater(threading.Thread):
    """Fetches the day's games from the NHL API in the background.

    API requests can take seconds, or run into their timeout, so they run here
    instead of in the render loop. The render loop picks up the newest result
    with take_update(); older results it never took are dropped.
    """

    def __init__(self, data_source, config):
        super().__init__(name='data-updater', daemon=True)
        self._data_source = data_source
        self._config = config
        self._lock = threading.Lock()
        self._latest_update = None
        self._stopped = threading.Event()

    def run(self):
        while not self._stopped.is_set():
            self._fetch()
            self._stopped.wait(self._config.update_rate)

    def stop(self):
        self._stopped.set()

    def take_update(self):
        """Return the newest ScheduleUpdate not taken yet, or None."""
        with self._lock:
            update, self._latest_update = self._latest_update, None
        return update

    def _fetch(self):
        date = parse_today(self._config)
        logging.debug("Fetching games for %s", date)
        try:
            _, games = self._data_source.load_day_schedule(date)
        except Exception:
            # Keep the thread alive; the next attempt follows after update_rate.
            logging.exception("Updating the schedule failed")
            return

        with self._lock:
            self._latest_update = ScheduleUpdate(date, games)
