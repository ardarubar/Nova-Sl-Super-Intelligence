import os

# Testler gerçek internete tünel açmasın.
os.environ.setdefault("SUPERZEKA_UZAK", "0")
# Testler kullanıcının ~/.superzeka/mod.json dosyasından etkilenmesin.
os.environ.setdefault("SUPERZEKA_MOD", "api")


class TekIsModeli:
    """Lokal mod testleri için sahte model: ISA tek görev verir, havari işi kontrolcüye bırakır, ISA onaylar."""
    def sohbet(self, sistem, kullanici, json_mod=True, max_tokens=3000):
        import json
        if "Sen ISA'sın: Nova Sl'nin şefi" in sistem:
            return json.dumps({"proje": "test", "gorevler": [{"sira": 1, "havari": "h1", "baslik": "iş", "tarif": "yap"}]})
        if "havarisin" in sistem:
            return json.dumps({"cozum": "", "dosyalar": [], "motor_istegi": "işi yap"})
        return json.dumps({"tamam": True, "kullaniciya": "Bitti.", "degerlendirme": "ok"})
