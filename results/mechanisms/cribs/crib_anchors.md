# Якоря: подпись → страница → имя

## Вопрос

Превращаются ли ручные связи «подпись → страница с рисунком»
в пары «подпись ↔ имя», пригодные для криба.

## Решение

Связи из `root_matches.tsv` и `jar_matches.tsv` сводятся в
`data/words/crib_anchors.tsv`; имена подтягиваются из
`plant_identifications.tsv` по странице и делятся на независимые
(Tucker, HerbalGram, botanical_list) и производные (Vatne).

## Числа

Связей: 12; с независимым именем: 11.

| подпись | основа | страница | имя | независимо |
|---|---|---|---|---|
| osal | okal | f41v | Coriandrum sativum; Coriander | да |
| orald | oral | f36r | Delphinium staphisagria; Delphinium | да |
| os | sheos | f72v2 | — | нет |
| choeesy | choees | f20r | Astragalus hypoglottis; Milk Vetch | да |
| okain | chokain | f8v | Symphytum officinale; Comfrey | да |
| okalyd | okaly | f41v | Coriandrum sativum; Coriander | да |
| okoraldy | okaldy | f43v | Fagopyrum esculentum; Buckwheat | да |
| otold | otod | f37r | Mentha longifolia; Mint | да |
| otold | told | f18v | Telfairia pedata; Fluted Pumpkin | да |
| otoram | oforam | f57r | Sherardia arvensis; Blue Field Madder | да |
| otorchety | otolchey | f20r | Astragalus hypoglottis; Milk Vetch | да |
| otorchety | otorchy | f8v | Symphytum officinale; Comfrey | да |

## Как воспроизвести таблицу

```
./run -m scripts.experiments.cribs.plants.anchors
```

<!-- provenance -->
*Команда:* `./run -m scripts.experiments.cribs.plants.anchors --write` · *HEAD:* `ab8503ffc1b1dfab889f644b3e05e60ca69d1dcd` · *Дата:* `2026-12-07T10:28:12+03:00`
