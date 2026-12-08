# Зачины строк по разделам и диалектам

## Вопрос

Один ли инвентарь зачинов у разделов и у Currier A/B, или у каждого свой?

## Предсказание

Если зачины — формулы, у разделов будут частично совпадать, частично
различаться; A/B, возможно, различаются сильнее.

## Статус

наблюдение

## Что сделано

`scripts/experiments/classes/openers.py`: первое слово каждой строки-абзаца,
разбивка по (раздел, Currier), топ-5 и доля топ-5.

## Числа

| раздел / Currier | строк | разных | топ-5 | зачины |
|---|---|---|---|---|
| astronomical / ? | 56 | 56 | 9% | teeodaiin shey epairody osaiin yteeoey shey epaiin o aiin 1, daiir okeody qoekeey sar oeteody oteey keey keo keeoda l 1, ycheo s o iim cheos aiin okesoe ar am shees dalaiin dam 1, cheodaiin chekeey s ar air s o ar cheey dair cthey 1, opodchol s ain aldy 1 |
| biological / B | 745 | 745 | 1% | kchedykary okeey qokar shyk chedy qotar shedy 1, dain shey ly ssheol qolchhdy chedykar chekeedy ror 1, qokain chal orchey qey kain sheeky ltain olkar or 1, dackhy lkamo ykeey lshey kal dy shey ok shey qokeedy 1, shey kar chey ckhey r ain ol olsheedy qokeey qoky 1 |
| cosmological / B | 74 | 74 | 7% | sain or or aiin opchdy 1, qotor sheedy shodaiin olfar ary 1, dair sheo oraiin chol daiin 1, ockhdar olkar shoral 1, roseer 1 |
| herbal / A | 1225 | 1225 | 0% | kchsy chydaiin ol o l tchey char cfhar am 1, yteey char or ochy dcho lkody okodar chody 1, da ckhy ckhockhy shy dksheey cthy kotchody dal 1, dol chokeo dair dam sochey chokody 1, potoy shol dair cphoal dar chey tody otoaiin shoshy 1 |
| herbal / B | 377 | 377 | 1% | psheoky odaiir qoy ofshod chypchey ypchedy ain chofo chephdy 1, dchey aiin adeeody ykecthey chedy ytedy dy checthedy ls 1, oaiin shcthy cthedy oloy ykeedy olchedy dal y sheey s aiin s 1, qokedy cheos ytedy qokedy ytedy chekedy daiin odam s aldy 1, saiin shedy eedy eedy s chy daiin cthedy qokeedy qokedy cthey 1 |
| pharmaceutical / A | 224 | 224 | 2% | dorsheoy ctheol qockhey dory sheor sholfchor dal chcthol 1, ral sheom keol chear shekor qokor daiin sar s aiin oky sam 1, oain or om otam okeom cheeor qokeody dar or om cheody 1, qokeol cheol saiin cheos cheol doleeey or cheom cheojam 1, yokeody cheom qoor cheeb ykeor shy sam 1 |
| stars / A | 80 | 80 | 6% | kor cholfy shofchy otoralchy chofchol sholy otaly dal m 1, dshodal or ckhy olchear char tal ytal ytar olchokal 1, ykechod dalaldam ytam choty otchy otaly shoty s 1, dshor sholar aiin shalom shaly dalchy oteom dal sholala 1, qor dchair am otar otar char ar al char ar ary ytalar cham 1 |
| stars / B | 1084 | 1084 | 0% | pchedal shdy ytechypchy otey lshey qoteey qotal shedy yshdal dain okal daldy 1, dain shek chcphhdy daloky opchedy peshol chep ar otchy sal lkeey sar ain ok chedy 1, yshdain sheek cheoty eeokal chedy chckhy or orol okaiin eeal ot kar otar cha l 1, ychedy qokedy okedy qokeey okey chdar ol loty chedaraly 1, pocharal okedar shedy oteey qokey lkar sheeky okalor shedy yt rkar ota okdy 1 |
| text_only / B | 198 | 198 | 3% | pdaiin oteedy opchedy chap chefchy shddy ypches cholpchd okedals 1, sair shekey qokeedar okal okedy qokeedy qokal okedy qokshd 1, ykshedy chady cthdy qokees cheeo okcho dy chekeey chedy chckhy 1, shdy qotedy chdy chedy qotedal chcpheor ykady dar qotey kol ar 1, qokeeody qokeody qokeody qokar sheky qokeeody okedy kodary 1 |

Общий топ-10: fachys ykal ar ataiin shol shory cthres y kor sholdy 1, sory ckhar or y kair chtaiin shar ase cthar cthar dan 1, syaiir sheky or ykaiin shod cthoary cthes daraiin sy 1, soiin oteey oteos roloty cthiar daiin okaiin or okan 1, sair y chear cthaiin cphar cfhaiin 1, ydaraishy 1, odar cy shol cphoy oydar sh s cfhoaiin shodary 1, yshey shody okchoy otchol chocthy os chy dain chor kos 1, daiin shos cfhol shody 1, dain os teody 1.

## Итог

Смотреть, совпадают ли зачины между разделами: общий зачин = общая формула,
разные = раздел диктует свой набор.

<!-- provenance -->
*Команда:* `./run -m scripts.experiments.classes.openers` · *HEAD:* `59ad6e2832e9d3c256343060ac6a56b7f9031e3c` · *Дата:* `2026-12-08T13:28:23+03:00`
