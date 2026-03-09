"""
GPS Reader — Read GPS coordinates from serial NMEA device or gpsd.
Includes demo mode for development without hardware.
"""

import time
import threading
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class GPSPosition:
    """A single GPS fix."""
    lat: float = 0.0
    lon: float = 0.0
    speed_kmh: float = 0.0
    heading: float = 0.0
    altitude: float = 0.0
    satellites: int = 0
    fix_quality: int = 0
    timestamp: float = field(default_factory=time.time)

    @property
    def is_valid(self) -> bool:
        return self.lat != 0.0 or self.lon != 0.0

    def to_dict(self) -> dict:
        return {
            "lat": round(self.lat, 7),
            "lon": round(self.lon, 7),
            "speed_kmh": round(self.speed_kmh, 1),
            "heading": round(self.heading, 1),
            "altitude": round(self.altitude, 1),
            "satellites": self.satellites,
        }


class GPSReader:
    """
    GPS reader with multiple backend support.
    
    Backends:
        - 'demo': Simulated GPS (Moscow route, for testing)
        - 'serial': Serial NMEA device (e.g. /dev/ttyUSB0)
        - 'gpsd': gpsd daemon
    """

    def __init__(self, backend: str = "demo", port: str = "/dev/ttyUSB0", baudrate: int = 9600):
        self.backend = backend
        self.port = port
        self.baudrate = baudrate
        self._position = GPSPosition()
        self._lock = threading.Lock()
        self._running = False
        self._thread: Optional[threading.Thread] = None

        # Demo route: points along a Moscow road
        self._demo_route = [
            (55.7558, 37.6173),  # Kremlin
            (55.7601, 37.6186),
            (55.7634, 37.6222),
            (55.7669, 37.6258),
            (55.7705, 37.6301),
            (55.7738, 37.6345),
            (55.7770, 37.6389),
            (55.7803, 37.6423),
            (55.7835, 37.6467),
            (55.7868, 37.6511),
        ]
        self._demo_idx = 0

    def start(self):
        """Start GPS reading in background thread."""
        if self._running:
            return

        self._running = True
        self._thread = threading.Thread(target=self._read_loop, daemon=True)
        self._thread.start()
        print(f"📍 GPS started (backend={self.backend})")

    def stop(self):
        """Stop GPS reader."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=3)
        print("📍 GPS stopped")

    @property
    def position(self) -> GPSPosition:
        with self._lock:
            return self._position

    def _read_loop(self):
        if self.backend == "demo":
            self._demo_loop()
        elif self.backend == "serial":
            self._serial_loop()
        elif self.backend == "gpsd":
            self._gpsd_loop()

    def _demo_loop(self):
        """Simulate GPS movement along a predefined route."""
        import random

        while self._running:
            lat, lon = self._demo_route[self._demo_idx % len(self._demo_route)]
            # Add small random jitter
            lat += random.uniform(-0.0001, 0.0001)
            lon += random.uniform(-0.0001, 0.0001)

            with self._lock:
                self._position = GPSPosition(
                    lat=lat,
                    lon=lon,
                    speed_kmh=round(random.uniform(20, 60), 1),
                    heading=round(random.uniform(0, 360), 1),
                    altitude=round(random.uniform(150, 200), 1),
                    satellites=random.randint(6, 12),
                    fix_quality=1,
                    timestamp=time.time(),
                )

            self._demo_idx += 1
            time.sleep(1.0)

    def _serial_loop(self):
        """Read NMEA sentences from serial port."""
        try:
            import serial
        except ImportError:
            print("❌ pyserial not installed. Install with: pip install pyserial")
            return

        try:
            ser = serial.Serial(self.port, self.baudrate, timeout=1)
            print(f"📍 GPS serial connected: {self.port}")
        except Exception as e:
            print(f"❌ GPS serial error: {e}")
            return

        while self._running:
            try:
                line = ser.readline().decode("ascii", errors="ignore").strip()
                if line.startswith("$GPGGA") or line.startswith("$GNGGA"):
                    self._parse_gga(line)
                elif line.startswith("$GPRMC") or line.startswith("$GNRMC"):
                    self._parse_rmc(line)
            except Exception:
                time.sleep(0.1)

        ser.close()

    def _gpsd_loop(self):
        """Read from gpsd daemon."""
        try:
            from gps import gps, WATCH_ENABLE
        except ImportError:
            print("❌ gpsd python library not installed. Install with: pip install gpsd-py3")
            return

        try:
            session = gps()
            session.stream(WATCH_ENABLE)

            while self._running:
                report = session.next()
                if report["class"] == "TPV":
                    with self._lock:
                        self._position = GPSPosition(
                            lat=getattr(report, "lat", 0.0),
                            lon=getattr(report, "lon", 0.0),
                            speed_kmh=getattr(report, "speed", 0.0) * 3.6,
                            heading=getattr(report, "track", 0.0),
                            altitude=getattr(report, "alt", 0.0),
                            timestamp=time.time(),
                        )
        except Exception as e:
            print(f"❌ gpsd error: {e}")

    def _parse_gga(self, sentence: str):
        """Parse $GPGGA sentence for position and fix quality."""
        parts = sentence.split(",")
        if len(parts) < 10:
            return
        try:
            lat = self._nmea_to_decimal(parts[2], parts[3])
            lon = self._nmea_to_decimal(parts[4], parts[5])
            fix = int(parts[6]) if parts[6] else 0
            sats = int(parts[7]) if parts[7] else 0
            alt = float(parts[9]) if parts[9] else 0

            with self._lock:
                self._position.lat = lat
                self._position.lon = lon
                self._position.fix_quality = fix
                self._position.satellites = sats
                self._position.altitude = alt
                self._position.timestamp = time.time()
        except (ValueError, IndexError):
            pass

    def _parse_rmc(self, sentence: str):
        """Parse $GPRMC sentence for speed and heading."""
        parts = sentence.split(",")
        if len(parts) < 9:
            return
        try:
            speed_knots = float(parts[7]) if parts[7] else 0
            heading = float(parts[8]) if parts[8] else 0

            with self._lock:
                self._position.speed_kmh = round(speed_knots * 1.852, 1)
                self._position.heading = heading
        except (ValueError, IndexError):
            pass

    @staticmethod
    def _nmea_to_decimal(coord: str, direction: str) -> float:
        if not coord:
            return 0.0
        if "." in coord:
            dot_pos = coord.index(".")
            degrees = float(coord[: dot_pos - 2])
            minutes = float(coord[dot_pos - 2:])
        else:
            return 0.0
        decimal = degrees + minutes / 60
        if direction in ("S", "W"):
            decimal = -decimal
        return round(decimal, 7)
