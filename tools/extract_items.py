import json
import re
import struct
import sys
import zipfile

ITM = 0x3ED

CATEGORIES = {
    0: "Разное", 1: "Амулеты", 2: "Доспехи", 3: "Пояса", 4: "Сапоги", 5: "Стрелы",
    6: "Наручи и перчатки", 7: "Шлемы", 8: "Ключи", 9: "Зелья", 10: "Кольца",
    11: "Свитки", 12: "Щиты", 13: "Еда", 14: "Снаряды для пращи", 15: "Луки",
    16: "Кинжалы", 17: "Булавы", 18: "Пращи", 19: "Короткие мечи", 20: "Длинные мечи",
    21: "Молоты", 22: "Моргенштерны", 23: "Цепы", 24: "Дротики", 25: "Топоры",
    26: "Посохи", 27: "Арбалеты", 28: "Кулачное оружие и атаки существ", 29: "Копья", 30: "Алебарды",
    31: "Болты", 32: "Плащи", 33: "Золото", 34: "Самоцветы", 35: "Жезлы",
    36: "Контейнеры", 37: "Книги", 38: "Фамильяры", 39: "Татуировки", 40: "Линзы",
    41: "Баклеры", 42: "Свечи", 44: "Дубины", 47: "Большие щиты", 49: "Средние щиты",
    53: "Малые щиты", 56: "Бутылки и фляги", 57: "Двуручные мечи",
    59: "Шкуры", 74: "Обломки снаряжения",
}

CODE_RE = re.compile(r"^[A-Z0-9_#!$@-]{1,8}$")


class Tlk:
    def __init__(self, data):
        sig, ver, _lang, count, base = struct.unpack_from("<4s4sHII", data, 0)
        assert sig == b"TLK " and ver == b"V1  ", (sig, ver)
        self.data, self.count, self.base = data, count, base

    def get(self, ref):
        if ref < 0 or ref >= self.count:
            return ""
        _flags, _sound, _vol, _pitch, off, length = struct.unpack_from("<H8sIIII", self.data, 18 + ref * 26)
        raw = self.data[self.base + off:self.base + off + length]
        return raw.decode("utf-8", "replace").replace("\r\n", "\n").strip()


def item_resources(obb):
    key = obb.read("chitin.key")
    _sig, _ver, n_bif, n_res, off_bif, off_res = struct.unpack_from("<4s4sIIII", key, 0)
    bifs = []
    for i in range(n_bif):
        _length, name_off, name_len, _loc = struct.unpack_from("<IIHH", key, off_bif + i * 12)
        bifs.append(key[name_off:name_off + name_len].rstrip(b"\0").decode().replace("\\", "/"))
    wanted = {}
    for i in range(n_res):
        name, rtype, locator = struct.unpack_from("<8sHI", key, off_res + i * 14)
        if rtype == ITM:
            wanted.setdefault(locator >> 20, {})[locator & 0x3FFF] = name.rstrip(b"\0").decode("latin1").upper()
    for bif_index, files in sorted(wanted.items()):
        bif = obb.read(bifs[bif_index])
        sig, ver, n_files, _n_tis, off_files = struct.unpack_from("<4s4sIII", bif, 0)
        assert sig == b"BIFF" and ver == b"V1  ", (bifs[bif_index], sig, ver)
        for j in range(n_files):
            loc, off, size, _t, _ = struct.unpack_from("<IIIHH", bif, off_files + j * 16)
            code = files.get(loc & 0x3FFF)
            if code:
                yield code, bif[off:off + size]


def main(main_obb, patch_obb, out_path):
    with zipfile.ZipFile(patch_obb) as patch:
        ru = Tlk(patch.read("lang/ru_RU/dialog.tlk"))
        en = Tlk(patch.read("lang/en_US/dialog.tlk"))
    items = []
    with zipfile.ZipFile(main_obb) as obb:
        for code, data in item_resources(obb):
            if data[:8] != b"ITM V1  " or not CODE_RE.match(code):
                continue
            unid, ident = struct.unpack_from("<ii", data, 0x08)
            category, = struct.unpack_from("<H", data, 0x1C)
            price, = struct.unpack_from("<I", data, 0x34)
            stack, = struct.unpack_from("<H", data, 0x38)
            weight, = struct.unpack_from("<I", data, 0x4C)
            unid_desc, ident_desc = struct.unpack_from("<ii", data, 0x50)
            enchant, = struct.unpack_from("<I", data, 0x60)
            name_ru = ru.get(ident) or ru.get(unid)
            name_en = en.get(ident) or en.get(unid)
            if not name_ru and not name_en:
                continue
            desc = ru.get(ident_desc) or ru.get(unid_desc)
            items.append({
                "code": code,
                "ru": name_ru,
                "en": name_en,
                "cat": category,
                "price": price,
                "stack": stack,
                "weight": weight,
                "ench": enchant,
                "desc": desc,
                "internal": not desc or "do not trans" in name_en.lower(),
            })
    items.sort(key=lambda i: (i["cat"], i["ru"].lower() or i["en"].lower(), i["code"]))
    used = sorted({i["cat"] for i in items})
    out = {
        "game": "Icewind Dale: Enhanced Edition 2.6.6.13",
        "categories": {str(c): CATEGORIES.get(c, f"Тип {c}") for c in used},
        "items": items,
    }
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print("items", len(items), "categories", len(used))
    print("unnamed categories", [c for c in used if c not in CATEGORIES])


if __name__ == "__main__":
    main(*sys.argv[1:4])
