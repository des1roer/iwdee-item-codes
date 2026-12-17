# Icewind Dale: Enhanced Edition — коды предметов

Справочник кодов предметов IWD:EE 2.6.6.13 с поиском по коду и названию на русском и английском.

Страница: https://des1roer.github.io/iwdee-item-codes/

## Как выдать предмет

- В меню «ЧИТЫ» сборки [iwd-gold](https://github.com/des1roer/iwd-gold): вписать в поле `КОД` или `КОД/кол-во` (например `AROW08/20`) и нажать «Создать».
- В консоли разработчика: `C:CreateItem("AROW08", 20)`.

## Откуда данные

`data/items.json` собран скриптом `tools/extract_items.py` из файлов игры: список ресурсов `ITM` берётся из `chitin.key` и BIF-архивов основного OBB, названия и описания — из `lang/ru_RU/dialog.tlk` и `lang/en_US/dialog.tlk` патч-OBB.

```sh
py -3 -I tools/extract_items.py main.5546.com.beamdog.icewinddale.obb patch.5546.com.beamdog.icewinddale.obb data/items.json
```

Записи без описания и с пометкой «do not translate» (атаки существ, оружие, создаваемое заклинаниями) помечены как служебные и на странице по умолчанию скрыты.
