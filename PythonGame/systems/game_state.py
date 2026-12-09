class GameState:
    """Sync and Desync energy state."""
    SYNC = "sync"
    DESYNC = "desync"
    RESYNC = "resync"

    def __init__(self):
        self.energy_max = 4.0
        self.energy = self.energy_max
        self.state = self.SYNC
        self.resync_timer = 0.0
        self.run_time = 0.0

    @property
    def desync(self):
        return self.state == self.DESYNC

    @desync.setter
    def desync(self, enabled):
        # Space toggles only between normal SYNC and DESYNC.
        if self.state == self.RESYNC:
            return
        self.state = self.DESYNC if enabled else self.SYNC

    def update(self, dt):
        if self.state == self.DESYNC:
            # Original: ENERGY_DRAIN_RATE = 1/4, scaled by max energy.
            self.energy = max(0.0, self.energy - 0.25 * dt * self.energy_max)
            if self.energy <= 0.0:
                self.energy = 0.0
                self.state = self.RESYNC
                self.resync_timer = 0.2
        elif self.state == self.RESYNC:
            self.resync_timer = max(0.0, self.resync_timer - dt)
            if self.resync_timer <= 0.0:
                self.state = self.SYNC
        elif self.state == self.SYNC:
            # Original: energy regenerates at 1/4 of max energy per second.
            self.energy = min(self.energy_max, self.energy + 0.25 * dt * self.energy_max)

    def add_sync_point_energy(self):
        self.energy = min(self.energy_max, self.energy + self.energy_max * 0.50)

    def reset_for_level(self):
        self.energy = self.energy_max
        self.state = self.SYNC
        self.resync_timer = 0.0

    def format_time(self):
        cs = int(self.run_time * 100)
        return f"{cs // 6000:02d}:{(cs // 100) % 60:02d}.{cs % 100:02d}"
