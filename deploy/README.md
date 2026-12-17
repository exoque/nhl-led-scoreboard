# Running the scoreboard on the Pi

These files run the scoreboard on the Raspberry Pi Zero W at boot.

| File | Goes to | Purpose |
| --- | --- | --- |
| `run_scoreboard` | `/home/pi/run_scoreboard` | Starts `main.py` with the LED matrix flags. |
| `nhl-scoreboard.service` | `/etc/systemd/system/nhl-scoreboard.service` | Runs `run_scoreboard` at boot and restarts it 10 s after a crash. |

`run_scoreboard` changes into `/home/pi/scoreboard`, a symlink to the
directory with `main.py`. That directory also holds the Pi's own
`config.json`, which must have `"debug_output": false`.

## Install

```sh
cp run_scoreboard /home/pi/ && chmod 755 /home/pi/run_scoreboard
sudo cp nhl-scoreboard.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now nhl-scoreboard
```

Control it with `sudo systemctl stop|start|restart nhl-scoreboard` and check
it with `systemctl status nhl-scoreboard`. The app logs to
`/home/pi/scoreboard/log/`.

## LED flags

- `--led-brightness=20` dims the panel. Because of the library's colour
  correction, white then uses only the 6 shortest of the 11 PWM time slices.
- `--led-pwm-lsb-nanoseconds=240` (default 130) makes every time slice
  longer. The panel refreshes at about 107 Hz instead of 174 Hz, and the
  LED refresh thread needs about 45% CPU instead of 65%. Brightness goes up
  about 13%, because each refresh shows more light. Values above about
  260 drop the refresh rate below 100 Hz, where flicker can show.
- Keep `--led-pwm-bits` at its default of 11. Fewer bits drop the shortest
  time slices, which are the ones a brightness of 20 uses: dim colours
  turn black.
