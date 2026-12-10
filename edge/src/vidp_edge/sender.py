"""Envoi vers le Cloud. 201 (créé) et 200 (doublon) valent tous deux accusé de réception."""
import requests


class Sender:
    def __init__(self, base_url: str, timeout: float):
        self.url = f"{base_url}/events"
        self.timeout = timeout
        self.session = requests.Session()

    def send(self, event: dict) -> bool:
        try:
            r = self.session.post(self.url, json=event, timeout=self.timeout)
        except requests.RequestException:
            return False
        if r.status_code in (200, 201):
            return True
        if r.status_code == 422:  # événement invalide : inutile de réessayer indéfiniment
            raise ValueError(f"Événement rejeté par le Cloud : {r.text[:200]}")
        return False
