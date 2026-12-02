#!/usr/bin/env python3
"""Writes the information pages around the game: /en, /tr, /de and their sub-pages.

The game itself is index.html and needs JavaScript; these pages are plain HTML so that search engines
and people who arrive from a search can read what the game is before they fly it.

Run from the repository root:   python3 docs/site-pages.py
Edit the text below, run it again, commit the pages it writes. Add new URLs to sitemap.xml by hand.
"""
import html, json, os, re

SITE = 'https://www.operationwindfall.online'
PLAY = 'https://play.google.com/store/apps/details?id=com.operationwindfall.app'
LANGS = ['en', 'tr', 'de']
# page key -> slug per language ('' is the language's home page)
SLUG = {
    'home': {'en': '', 'tr': '', 'de': ''},
    'planes': {'en': 'aircraft', 'tr': 'ucaklar', 'de': 'flugzeuge'},
    'howto': {'en': 'how-to-play', 'tr': 'nasil-oynanir', 'de': 'steuerung'},
}


def path(lang, page):
    s = SLUG[page][lang]
    return '/' + lang + ('/' + s if s else '')


UI = {
    'en': dict(play='Play now', nav=['The game', 'Aircraft', 'How to play'], privacy='Privacy', store='Get it on Google Play', foot='Operation Windfall runs in the browser. No adverts, no account needed.', other='In other languages'),
    'tr': dict(play='Hemen oyna', nav=['Oyun', 'Uçaklar', 'Nasıl oynanır'], privacy='Gizlilik', store="Google Play'den indir", foot='Operation Windfall tarayıcıda çalışır. Reklam yok, hesap gerekmez.', other='Diğer diller'),
    'de': dict(play='Jetzt spielen', nav=['Das Spiel', 'Flugzeuge', 'Steuerung'], privacy='Datenschutz', store='Bei Google Play laden', foot='Operation Windfall läuft im Browser. Keine Werbung, kein Konto nötig.', other='In anderen Sprachen'),
}
LANG_NAME = {'en': 'English', 'tr': 'Türkçe', 'de': 'Deutsch'}

CSS = """
:root{color-scheme:light;--paper:#e7dcc0;--edge:#cfc19c;--type:#29281f;--dim:#5d5a48;--olive:#47552f;--stamp:#a8372b;--ink:#0c1210}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--ink);color:var(--type);font:17px/1.6 'Courier Prime','Courier New',Courier,monospace}
a{color:inherit}
.top{display:flex;flex-wrap:wrap;align-items:center;gap:8px 20px;padding:14px max(18px,env(safe-area-inset-left));color:#f3eede;font:600 15px/1 'Saira Condensed','Arial Narrow',system-ui,sans-serif;letter-spacing:.14em;text-transform:uppercase}
.top a{text-decoration:none;padding:6px 0}.top a[aria-current]{border-bottom:2px solid #ffc86a}.top .brand{font-weight:700;margin-right:auto}
.top .langs{display:flex;gap:12px;opacity:.8;letter-spacing:.08em}
main{max-width:880px;margin:0 auto 40px;padding:34px clamp(18px,5vw,56px) 44px;background:var(--paper) repeating-linear-gradient(0deg,transparent 0 27px,rgba(41,40,31,.05) 27px 28px);border:1px solid var(--edge)}
h1,h2,h3{font-family:'Saira Stencil One','Impact','Arial Narrow',sans-serif;font-weight:400;text-transform:uppercase;line-height:1.05;text-wrap:balance;margin:0}
h1{font-size:clamp(32px,7vw,54px)}h2{font-size:clamp(23px,4.4vw,31px);margin-top:44px;padding-top:20px;border-top:2px solid var(--type)}
h3{font-size:20px;margin-top:26px}
p,ul,ol,dl{margin:12px 0 0}ul,ol{padding-left:22px}li{margin-top:6px}
.lede{font-size:19px;max-width:60ch}
.go{display:inline-block;margin-top:22px;padding:14px 26px 12px;background:var(--olive);color:#f3eede;text-decoration:none;font:700 19px/1 'Saira Condensed','Arial Narrow',system-ui,sans-serif;letter-spacing:.18em;text-transform:uppercase}
.go:hover{background:#39451f}
.go.alt{background:none;color:var(--type);box-shadow:inset 0 0 0 2px var(--type)}.go{margin-right:10px}.go.alt:hover{background:rgba(41,40,31,.1)}
figure{margin:26px 0 0}figure img{display:block;width:100%;height:auto;border:1.5px solid var(--type)}figcaption{font-size:14px;color:var(--dim);margin-top:6px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:18px;margin-top:18px}
.card{border:1.5px solid var(--type);padding:14px 16px;background:rgba(255,255,255,.22)}.card h3{margin-top:0}
.by{font-size:14px;color:var(--dim);letter-spacing:.06em;text-transform:uppercase;margin-top:4px}
.in{border-left:3px solid var(--olive);padding-left:10px}
dl.keys{display:grid;grid-template-columns:auto 1fr;gap:8px 18px}dl.keys dt{font-weight:700;white-space:nowrap}dl.keys dd{margin:0}
.crumb{font-size:14px;color:var(--dim);margin:0 0 14px}
footer{max-width:880px;margin:0 auto;padding:0 18px 44px;color:rgba(243,238,222,.75);font-size:14px}footer a{color:#f3eede}
"""

SHOTS = {
    'dogfight': {'en': 'A dogfight at dusk over the Pacific', 'tr': 'Pasifik üzerinde alacakaranlıkta it dalaşı', 'de': 'Kurvenkampf in der Abenddämmerung über dem Pazifik'},
    'carrier': {'en': 'Coming home: the approach to the carrier', 'tr': 'Eve dönüş: uçak gemisine yaklaşma', 'de': 'Heimkehr: der Anflug auf den Träger'},
    'ground-attack': {'en': 'Ground attack on a defended position', 'tr': 'Savunulan bir mevziye yer taarruzu', 'de': 'Tiefangriff auf eine verteidigte Stellung'},
    'winter': {'en': 'A winter sortie over the Baltic', 'tr': 'Baltık üzerinde bir kış sortisi', 'de': 'Ein Wintereinsatz über der Ostsee'},
}


LAZY = ' loading="lazy"'
CUR = ' aria-current="page"'


def fig(name, lang, lazy=True):
    alt = html.escape(SHOTS[name][lang])
    return f'<figure><img src="/img/shots/{name}.webp" width="1280" height="589" alt="{alt}"{LAZY if lazy else ""}><figcaption>{alt}</figcaption></figure>'


# ---------------------------------------------------------------- home pages
HOME = {}
HOME['en'] = dict(
    title='WW2 Air Combat Game – Play Free in Your Browser | Operation Windfall',
    desc='Operation Windfall is a free WW2 air combat game that runs in the browser. Fly sixteen fighters, land on carriers, dogfight 4 v 4 online. No download, no adverts.',
    h1='A WW2 air combat game in your browser',
    body=lambda: f"""
<p class="lede">Operation Windfall is a Second World War flying game you play straight from a web page. Take off from an aircraft carrier or a forward airstrip, fight enemy patrols, bomb and strafe ground targets, and then bring the aircraft home and land it yourself.</p>
<p>There is nothing to download and nothing to pay for. It runs on a computer with keyboard and mouse or a gamepad, and on a phone or tablet with touch controls. The game is in English, Turkish and German.</p>
<a class="go" href="/?lang=en">Play now</a>
{fig('dogfight', 'en', False)}

<h2>What you do in a sortie</h2>
<p>Every flight is a complete sortie: a typed briefing, a take-off, the fight, and a landing that counts. A debrief afterwards tells you how you shot, how much damage you took and how hard you put her down.</p>
<ul>
<li><b>Dogfights.</b> Enemy fighters come in waves. Speed, turning and overheating guns all matter, and each aircraft type flies differently.</li>
<li><b>Ground attack.</b> Radar stations, gun batteries, fuel dumps, ships at anchor, tanks and infantry camps, hit with guns, rockets and bombs.</li>
<li><b>Carrier landings.</b> Wheels down, throttle back, and catch the deck. A practice mode starts you on the final approach as often as you like.</li>
</ul>
{fig('carrier', 'en')}

<h2>Four theatres of the war, 1942 to 1944</h2>
<div class="grid">
<div class="card"><h3>South Pacific, 1942</h3><p>Operation Windfall. An F4F Wildcat of the US Navy flies from a carrier against radar stations that watch a strait.</p></div>
<div class="card"><h3>English Channel, 1943</h3><p>Operation Lantern. A Hawker Typhoon of the Royal Air Force goes low across the water.</p></div>
<div class="card"><h3>Mediterranean, 1943</h3><p>Operation Sirocco. A P-40 Kittyhawk of the Desert Air Force over islands and anchored shipping.</p></div>
<div class="card"><h3>Baltic Sea, 1944</h3><p>Operation Winter Star. A Yak-9T of the Red Air Force flies in snow, covering a flotilla.</p></div>
</div>
<p>Three more sorties are pure flying jobs: a fighter sweep, the defence of the carrier against bombers, and a bomber escort. When the four theatres are flown, a later campaign opens: Korea, 1950, over the Pusan perimeter.</p>
{fig('ground-attack', 'en')}

<h2>Sixteen aircraft to fly</h2>
<p>Four types come with the four theatres. The others are earned by flying or bought in the supply depot, among them Spitfire, Hurricane, P-51D Mustang, F4U Corsair, F6F Hellcat, P-47D Thunderbolt, Hawker Tempest, La-5FN, Yak-3, A6M Zero, Bf 109 G and Fw 190 A. Each has its own speed, turn, armour and guns.</p>
<p><a href="/en/aircraft">See all sixteen aircraft and what each is good at</a></p>

<h2>Online battles, four against four</h2>
<p>Online matches start at once, because bots take the empty seats. Friends who share a squadron code fly on the same side.</p>
<ul>
<li><b>Team dogfight.</b> Four against four, five minutes, first side to 25.</li>
<li><b>Zone control.</b> Three rings in the sky to take and hold. First side to 100.</li>
<li><b>Carrier strike.</b> Each side has a carrier. Sink theirs before they sink yours.</li>
<li><b>Island assault and island campaign.</b> Troops and tanks fight for strongpoints below while you fly close support. First side to 200.</li>
<li><b>Campaign.</b> Twenty chapters on four fronts, flown with three wingmen.</li>
</ul>

<h2>A pilot who gets better</h2>
<p>Flying earns skill points, requisition points and stars. They open a pilot skill tree, fittings for the aircraft, paints and flying kit. Nothing is sold: everything is earned in the cockpit. A pilot name is enough to enter the live ranking, and you can delete your pilot from inside the game at any time.</p>
{fig('winter', 'en')}

<h2>Questions</h2>
<h3>Is it free?</h3><p>Yes. It is free to play and has no adverts. The Android app sells optional war bonds for more aircraft, pilots, paint and ammunition.</p>
<h3>Do I need to install anything?</h3><p>No. It runs in a current browser with WebGL. You can add it to the home screen of a phone or install it from the address bar on a computer, and it then opens full screen.</p>
<h3>Does it work on a phone?</h3><p>Yes, with touch controls: the left thumb steers, buttons on the right fire and drop. On Android you can also install it as an app from <a href="{PLAY}&amp;hl=en" rel="noopener">Google Play</a>.</p>
<p><a href="/en/how-to-play">Controls and first-flight tips</a></p>
<a class="go" href="/?lang=en">Take off</a>
""")

HOME['tr'] = dict(
    title='2. Dünya Savaşı Uçak Oyunu – Tarayıcıda Ücretsiz Oyna | Operation Windfall',
    desc='Operation Windfall, tarayıcıda çalışan ücretsiz bir 2. Dünya Savaşı uçak savaş oyunu. On altı avcı uçağı, uçak gemisine iniş, 4\'e 4 çevrimiçi it dalaşı. İndirme yok, reklam yok.',
    h1='Tarayıcıda 2. Dünya Savaşı uçak oyunu',
    body=lambda: f"""
<p class="lede">Operation Windfall, doğrudan bir web sayfasından oynanan bir İkinci Dünya Savaşı uçak savaş oyunu. Bir uçak gemisinden ya da ileri pistten havalan, düşman devriyeleriyle it dalaşına gir, yer hedeflerini bombala ve tara, sonra uçağını eve getir ve kendin indir.</p>
<p>İndirilecek bir şey yok, ödenecek bir şey yok. Bilgisayarda klavye ve fareyle ya da oyun koluyla, telefonda ve tablette dokunmatik kontrollerle oynanır. Oyun Türkçe, İngilizce ve Almanca.</p>
<a class="go" href="/?lang=tr">Hemen oyna</a>
{fig('dogfight', 'tr', False)}

<h2>Bir sortide neler yaparsın</h2>
<p>Her uçuş baştan sona bir sortidir: daktiloyla yazılmış bir brifing, kalkış, çatışma ve sayılan bir iniş. Uçuştan sonraki değerlendirme nasıl ateş ettiğini, ne kadar hasar aldığını ve uçağı ne kadar sert indirdiğini söyler.</p>
<ul>
<li><b>İt dalaşı.</b> Düşman avcıları dalga dalga gelir. Hız, dönüş ve ısınan silahlar önemlidir; her uçak tipi farklı uçar.</li>
<li><b>Yer taarruzu.</b> Radar istasyonları, top bataryaları, yakıt depoları, demirdeki gemiler, tanklar ve piyade kampları; makineli tüfek, roket ve bombayla vurulur.</li>
<li><b>Uçak gemisine iniş.</b> Tekerlekleri indir, gazı kes, güverteyi yakala. Prova modu seni istediğin kadar son yaklaşmadan başlatır.</li>
</ul>
{fig('carrier', 'tr')}

<h2>Savaşın dört cephesi, 1942–1944</h2>
<div class="grid">
<div class="card"><h3>Güney Pasifik, 1942</h3><p>Operation Windfall. ABD Donanması'na ait bir F4F Wildcat, bir boğazı gözleyen radar istasyonlarına karşı uçak gemisinden kalkar.</p></div>
<div class="card"><h3>Manş Denizi, 1943</h3><p>Operation Lantern. Kraliyet Hava Kuvvetleri'nin bir Hawker Typhoon'u suyun üzerinden alçaktan girer.</p></div>
<div class="card"><h3>Akdeniz, 1943</h3><p>Operation Sirocco. Çöl Hava Kuvvetleri'nin bir P-40 Kittyhawk'ı adaların ve demirli gemilerin üzerinde.</p></div>
<div class="card"><h3>Baltık Denizi, 1944</h3><p>Operation Winter Star. Kızıl Hava Kuvvetleri'nin bir Yak-9T'si karda uçar ve bir filoyu korur.</p></div>
</div>
<p>Üç sorti daha yalnızca uçuculuk ister: avcı taraması, uçak gemisinin bombardıman uçaklarına karşı savunması ve bombardıman refakati. Dört cephe uçulunca sonraki sefer açılır: Kore, 1950, Pusan çemberi.</p>
{fig('ground-attack', 'tr')}

<h2>Uçabileceğin on altı uçak</h2>
<p>Dört tip dört cepheyle birlikte gelir. Ötekiler uçarak kazanılır ya da ikmal deposundan alınır; aralarında şunlar var: Spitfire, Hurricane, P-51D Mustang, F4U Corsair, F6F Hellcat, P-47D Thunderbolt, Hawker Tempest, La-5FN, Yak-3, A6M Zero, Bf 109 G ve Fw 190 A. Her birinin hızı, dönüşü, zırhı ve silahı farklıdır.</p>
<p><a href="/tr/ucaklar">On altı uçağın hepsi ve her birinin güçlü yanı</a></p>

<h2>Çevrimiçi muharebeler: dörde dört</h2>
<p>Çevrimiçi maçlar hemen başlar, çünkü boş koltukları botlar doldurur. Aynı filo kodunu paylaşan arkadaşlar aynı tarafta uçar.</p>
<ul>
<li><b>Takım it dalaşı.</b> Dörde dört, beş dakika; 25'e ilk ulaşan taraf kazanır.</li>
<li><b>Bölge hâkimiyeti.</b> Gökyüzünde alınıp tutulacak üç halka. 100'e ilk ulaşan kazanır.</li>
<li><b>Gemi avı.</b> Her tarafın bir uçak gemisi var. Onlar seninkini batırmadan sen onlarınkini batır.</li>
<li><b>Ada çıkarması ve ada harekâtı.</b> Aşağıda askerler ve tanklar mevziler için savaşırken sen yakın destek uçarsın. 200'e ilk ulaşan kazanır.</li>
<li><b>Sefer.</b> Dört cephede yirmi bölüm, üç kanat arkadaşıyla uçulur.</li>
</ul>

<h2>Uçtukça gelişen bir pilot</h2>
<p>Uçmak yetenek puanı, tahsis puanı ve yıldız kazandırır. Bunlar pilot yetenek ağacını, uçak parçalarını, boyaları ve uçuş teçhizatını açar. Hiçbir şey satılmaz: her şey kokpitte kazanılır. Canlı sıralamaya girmek için bir pilot adı yeter; pilotunu istediğin an oyunun içinden silebilirsin.</p>
{fig('winter', 'tr')}

<h2>Sorular</h2>
<h3>Ücretsiz mi?</h3><p>Evet. Oynaması ücretsizdir ve reklam yoktur. Android uygulamasında daha fazla uçak, pilot, boya ve mühimmat için isteğe bağlı savaş bonosu satılır.</p>
<h3>Bir şey kurmam gerekiyor mu?</h3><p>Hayır. WebGL destekleyen güncel bir tarayıcıda çalışır. Telefonda ana ekrana ekleyebilir, bilgisayarda adres çubuğundan kurabilirsin; o zaman tam ekran açılır.</p>
<h3>Telefonda oynanır mı?</h3><p>Evet, dokunmatik kontrollerle: sol başparmak yönlendirir, sağdaki düğmeler ateş eder ve bomba bırakır. Android'de uygulama olarak <a href="{PLAY}&amp;hl=tr" rel="noopener">Google Play</a>'den de kurabilirsin.</p>
<p><a href="/tr/nasil-oynanir">Kontroller ve ilk uçuş için ipuçları</a></p>
<a class="go" href="/?lang=tr">Havalan</a>
""")

HOME['de'] = dict(
    title='Flugzeugspiel im 2. Weltkrieg – kostenlos im Browser | Operation Windfall',
    desc='Operation Windfall ist ein kostenloses Luftkampfspiel im Zweiten Weltkrieg, direkt im Browser. Sechzehn Jäger, Trägerlandungen, Online-Luftkämpfe 4 gegen 4. Ohne Download, ohne Werbung.',
    h1='Luftkampf im 2. Weltkrieg, direkt im Browser',
    body=lambda: f"""
<p class="lede">Operation Windfall ist ein Flugzeugspiel im Zweiten Weltkrieg, das du direkt auf einer Webseite spielst. Starte von einem Flugzeugträger oder einem Feldflugplatz, kämpfe gegen feindliche Patrouillen, greif Bodenziele mit Bomben und Bordwaffen an, bring die Maschine nach Hause und lande sie selbst.</p>
<p>Es gibt nichts herunterzuladen und nichts zu bezahlen. Am Computer fliegst du mit Tastatur und Maus oder mit einem Gamepad, auf dem Handy und dem Tablet mit Touch-Steuerung. Das Spiel gibt es auf Deutsch, Englisch und Türkisch.</p>
<a class="go" href="/?lang=de">Jetzt spielen</a>
{fig('dogfight', 'de', False)}

<h2>Was in einem Einsatz passiert</h2>
<p>Jeder Flug ist ein ganzer Einsatz: eine getippte Einsatzbesprechung, der Start, der Kampf und eine Landung, die zählt. Die Nachbesprechung zeigt, wie du geschossen hast, wie viel Schaden du genommen hast und wie hart du aufgesetzt hast.</p>
<ul>
<li><b>Kurvenkampf.</b> Feindliche Jäger kommen in Wellen. Fahrt, Kurvenradius und heiss geschossene Waffen zählen, und jeder Flugzeugtyp fliegt sich anders.</li>
<li><b>Tiefangriff.</b> Radarstationen, Geschützbatterien, Treibstofflager, Schiffe vor Anker, Panzer und Infanterielager, bekämpft mit Bordwaffen, Raketen und Bomben.</li>
<li><b>Trägerlandung.</b> Fahrwerk raus, Gas weg, das Deck treffen. Im Übungsmodus beginnst du so oft du willst im Endanflug.</li>
</ul>
{fig('carrier', 'de')}

<h2>Vier Kriegsschauplätze, 1942 bis 1944</h2>
<div class="grid">
<div class="card"><h3>Südpazifik, 1942</h3><p>Operation Windfall. Eine F4F Wildcat der US Navy startet vom Träger gegen Radarstationen, die eine Meerenge überwachen.</p></div>
<div class="card"><h3>Ärmelkanal, 1943</h3><p>Operation Lantern. Eine Hawker Typhoon der Royal Air Force fliegt im Tiefflug über das Wasser.</p></div>
<div class="card"><h3>Mittelmeer, 1943</h3><p>Operation Sirocco. Eine P-40 Kittyhawk der Desert Air Force über Inseln und Schiffen vor Anker.</p></div>
<div class="card"><h3>Ostsee, 1944</h3><p>Operation Winter Star. Eine Jak-9T der Roten Luftflotte fliegt im Schnee und deckt eine Flottille.</p></div>
</div>
<p>Drei weitere Einsätze sind reine Fliegerarbeit: freie Jagd, die Verteidigung des Trägers gegen Bomber und Begleitschutz für Bomber. Sind die vier Schauplätze geflogen, öffnet sich ein späterer Feldzug: Korea, 1950, am Pusan-Perimeter.</p>
{fig('ground-attack', 'de')}

<h2>Sechzehn Flugzeuge</h2>
<p>Vier Typen gehören zu den vier Schauplätzen. Die übrigen werden erflogen oder im Nachschublager gekauft, darunter Spitfire, Hurricane, P-51D Mustang, F4U Corsair, F6F Hellcat, P-47D Thunderbolt, Hawker Tempest, La-5FN, Jak-3, A6M Zero, Bf 109 G und Fw 190 A. Jede Maschine hat ihre eigene Geschwindigkeit, Wendigkeit, Panzerung und Bewaffnung.</p>
<p><a href="/de/flugzeuge">Alle sechzehn Flugzeuge und ihre Stärken</a></p>

<h2>Online-Gefechte: vier gegen vier</h2>
<p>Online-Gefechte beginnen sofort, weil Bots die leeren Plätze übernehmen. Freunde mit demselben Staffelcode fliegen auf derselben Seite.</p>
<ul>
<li><b>Team-Luftkampf.</b> Vier gegen vier, fünf Minuten, wer zuerst 25 hat, gewinnt.</li>
<li><b>Zonenkontrolle.</b> Drei Ringe am Himmel, die erobert und gehalten werden. Wer zuerst 100 hat, gewinnt.</li>
<li><b>Trägerjagd.</b> Jede Seite hat einen Flugzeugträger. Versenke ihren, bevor sie deinen versenken.</li>
<li><b>Inselsturm und Inselfeldzug.</b> Unten kämpfen Truppen und Panzer um Stützpunkte, du fliegst Luftnahunterstützung. Wer zuerst 200 hat, gewinnt.</li>
<li><b>Feldzug.</b> Zwanzig Kapitel an vier Fronten, geflogen mit drei Flügelmännern.</li>
</ul>

<h2>Ein Pilot, der besser wird</h2>
<p>Fliegen bringt Fähigkeitspunkte, Zuteilungspunkte und Sterne. Damit öffnest du den Fähigkeitsbaum des Piloten, Ausrüstung für die Maschine, Anstriche und Fliegerausrüstung. Verkauft wird nichts: alles wird im Cockpit verdient. Für die Rangliste genügt ein Pilotenname, und du kannst deinen Piloten jederzeit im Spiel löschen.</p>
{fig('winter', 'de')}

<h2>Fragen</h2>
<h3>Ist es kostenlos?</h3><p>Ja. Das Spiel ist kostenlos und ohne Werbung. In der Android-App gibt es optionale Kriegsanleihen für weitere Flugzeuge, Piloten, Lackierungen und Munition.</p>
<h3>Muss ich etwas installieren?</h3><p>Nein. Es läuft in einem aktuellen Browser mit WebGL. Auf dem Handy kannst du es zum Startbildschirm hinzufügen, am Computer über die Adressleiste installieren; dann öffnet es im Vollbild.</p>
<h3>Läuft es auf dem Handy?</h3><p>Ja, mit Touch-Steuerung: der linke Daumen steuert, die Tasten rechts feuern und werfen ab. Auf Android kannst du es auch als App bei <a href="{PLAY}&amp;hl=de" rel="noopener">Google Play</a> installieren.</p>
<p><a href="/de/steuerung">Steuerung und Tipps für den ersten Flug</a></p>
<a class="go" href="/?lang=de">Starten</a>
""")

# ---------------------------------------------------------------- aircraft
# name, service (en, tr, de), how it is opened, history (en, tr, de), in the game (en, tr, de)
FREE = {'en': 'Free: flies the {0} sortie', 'tr': 'Ücretsiz: {0} sortisinin uçağı', 'de': 'Frei: fliegt den Einsatz {0}'}
RP = {'en': '{0} requisition points', 'tr': '{0} tahsis puanı', 'de': '{0} Zuteilungspunkte'}
STAR = {'en': 'Opens at {0} stars', 'tr': '{0} yıldızda açılır', 'de': 'Öffnet bei {0} Sternen'}
TH = {'pac': ('South Pacific', 'Güney Pasifik', 'Südpazifik'), 'cha': ('Channel', 'Manş', 'Ärmelkanal'), 'med': ('Mediterranean', 'Akdeniz', 'Mittelmeer'), 'bal': ('Baltic', 'Baltık', 'Ostsee')}
PLANES = [
    ('F4F Wildcat', ('US Navy', 'ABD Donanması', 'US Navy'), ('free', 'pac'),
     ('Grumman\'s stubby carrier fighter held the line for the US Navy in 1942, at Midway and over Guadalcanal, until newer types arrived.',
      'Grumman\'ın tıknaz uçak gemisi avcısı, yeni tipler gelene kadar 1942\'de Midway\'de ve Guadalcanal üzerinde ABD Donanması\'nın yükünü taşıdı.',
      'Grummans gedrungener Trägerjäger hielt 1942 bei Midway und über Guadalcanal die Stellung für die US Navy, bis neuere Typen kamen.'),
     ('A forgiving first aircraft with a little extra armour.', 'Biraz fazla zırhı olan, hata affeden bir ilk uçak.', 'Eine gutmütige erste Maschine mit etwas mehr Panzerung.')),
    ('Hawker Typhoon', ('Royal Air Force', 'Kraliyet Hava Kuvvetleri', 'Royal Air Force'), ('free', 'cha'),
     ('Designed as an interceptor, the Typhoon found its trade low down: cannon and rockets against shipping, trains and armour across the Channel.',
      'Önleme uçağı olarak tasarlanan Typhoon asıl işini alçakta buldu: Manş\'ın karşısında gemilere, trenlere ve zırhlılara karşı top ve roket.',
      'Als Abfangjäger entworfen, fand die Typhoon ihr Handwerk im Tiefflug: Kanonen und Raketen gegen Schiffe, Züge und Panzer jenseits des Kanals.'),
     ('Heavy guns and thick armour, but she turns wide.', 'Ağır silah, kalın zırh; ama geniş döner.', 'Schwere Waffen und dicke Panzerung, aber ein weiter Kurvenradius.')),
    ('P-40 Kittyhawk', ('Desert Air Force', 'Çöl Hava Kuvvetleri', 'Desert Air Force'), ('free', 'med'),
     ('Kittyhawk was the Commonwealth name for the later Curtiss P-40s. They were the workhorse fighter-bombers of the desert war and the Mediterranean.',
      'Kittyhawk, sonraki Curtiss P-40\'lara İngiliz Milletler Topluluğu\'nun verdiği addı. Çöl savaşının ve Akdeniz\'in yük beygiri avcı-bombardıman uçağıydı.',
      'Kittyhawk hiessen die späteren Curtiss P-40 im Commonwealth. Sie waren die Arbeitspferde unter den Jagdbombern im Wüstenkrieg und im Mittelmeer.'),
     ('Balanced in everything: a good aircraft to learn bombing in.', 'Her yönüyle dengeli: bombalamayı öğrenmek için iyi bir uçak.', 'In allem ausgewogen: gut, um das Bombenwerfen zu lernen.')),
    ('Yak-9T', ('Red Air Force', 'Kızıl Hava Kuvvetleri', 'Rote Luftflotte'), ('free', 'bal'),
     ('The T stood for tank: this Yakovlev carried a 37 mm cannon firing through the propeller hub, heavy enough for armour and small ships.',
      'T, tank demekti: bu Yakovlev, pervane göbeğinden ateş eden 37 mm\'lik bir top taşırdı; zırhlılara ve küçük gemilere yetecek kadar ağırdı.',
      'Das T stand für Panzer: Diese Jakowlew trug eine 37-mm-Kanone, die durch die Propellernabe schoss, schwer genug für Panzer und kleine Schiffe.'),
     ('Hits hard and turns well; the armour is thin.', 'Sert vurur, iyi döner; zırhı incedir.', 'Trifft hart und kurvt gut; die Panzerung ist dünn.')),
    ('Hawker Hurricane', ('Royal Air Force', 'Kraliyet Hava Kuvvetleri', 'Royal Air Force'), ('rp', 400),
     ('The RAF\'s most numerous fighter in the Battle of Britain in 1940. Sturdy, simple to repair and a steady gun platform.',
      '1940\'taki Britanya Savaşı\'nda RAF\'ın en kalabalık avcısı. Sağlam, onarımı kolay ve dengeli bir silah platformu.',
      'Der zahlenmässig stärkste Jäger der RAF in der Luftschlacht um England 1940. Robust, leicht zu reparieren und eine ruhige Waffenplattform.'),
     ('Not fast, but tough and tight in the turn.', 'Hızlı değil, ama dayanıklı ve dar döner.', 'Nicht schnell, aber zäh und eng in der Kurve.')),
    ('Supermarine Spitfire', ('Royal Air Force', 'Kraliyet Hava Kuvvetleri', 'Royal Air Force'), ('rp', 600),
     ('R. J. Mitchell\'s fighter with the elliptical wing served from the first day of the war to the last, in more versions than almost any other aircraft.',
      'R. J. Mitchell\'in eliptik kanatlı avcısı savaşın ilk gününden son gününe kadar, neredeyse başka hiçbir uçakta olmadığı kadar çok sürümle görev yaptı.',
      'R. J. Mitchells Jäger mit dem elliptischen Flügel flog vom ersten bis zum letzten Kriegstag, in mehr Versionen als fast jedes andere Flugzeug.'),
     ('One of the best turners in the park, with lighter armour.', 'Parkın en iyi dönenlerinden; zırhı daha hafif.', 'Einer der besten Kurvenkämpfer im Park, mit leichterer Panzerung.')),
    ('La-5FN', ('Red Air Force', 'Kızıl Hava Kuvvetleri', 'Rote Luftflotte'), ('rp', 700),
     ('Lavochkin\'s radial-engined fighter reached the front in numbers in 1943 and met the German fighters on even terms at low and medium height.',
      'Lavochkin\'in yıldız motorlu avcısı 1943\'te cepheye kalabalık geldi ve alçak ve orta irtifada Alman avcılarıyla başa baş dövüştü.',
      'Lawotschkins Jäger mit Sternmotor kam 1943 in grosser Zahl an die Front und war den deutschen Jägern in niedriger und mittlerer Höhe ebenbürtig.'),
     ('Quick, agile and well armed: a good all-rounder.', 'Hızlı, çevik ve iyi silahlı: iyi bir çok yönlü uçak.', 'Schnell, wendig und gut bewaffnet: ein guter Allrounder.')),
    ('F4U Corsair', ('US Navy', 'ABD Donanması', 'US Navy'), ('rp', 900),
     ('Vought bent the wing into an inverted gull to give a huge propeller room. Marine squadrons made the Corsair famous over the Solomon Islands.',
      'Vought, dev pervaneye yer açmak için kanadı ters martı biçiminde büktü. Corsair\'ı Solomon Adaları üzerinde deniz piyade filoları ünlü yaptı.',
      'Vought knickte den Flügel zum umgekehrten Möwenflügel, damit ein riesiger Propeller Platz fand. Staffeln des Marine Corps machten die Corsair über den Salomonen berühmt.'),
     ('Fast and well protected; she needs room to turn.', 'Hızlı ve iyi korunmuş; dönmek için yer ister.', 'Schnell und gut geschützt; zum Kurven braucht sie Platz.')),
    ('P-51D Mustang', ('US Army Air Forces', 'ABD Kara Kuvvetleri Hava Kuvvetleri', 'US Army Air Forces'), ('rp', 1100),
     ('With a Merlin engine and drop tanks the Mustang could escort bombers all the way to Berlin and back. The D model brought the bubble canopy.',
      'Merlin motoru ve ek yakıt tanklarıyla Mustang, bombardıman uçaklarına Berlin\'e kadar gidiş dönüş refakat edebiliyordu. D modeli damla kanopiyi getirdi.',
      'Mit Merlin-Motor und Zusatztanks konnte die Mustang Bomber bis Berlin und zurück begleiten. Die D-Version brachte die Vollsichthaube.'),
     ('The fastest aircraft in the park.', 'Parkın en hızlı uçağı.', 'Das schnellste Flugzeug im Park.')),
    ('Hawker Tempest', ('Royal Air Force', 'Kraliyet Hava Kuvvetleri', 'Royal Air Force'), ('star', 15),
     ('The Typhoon\'s successor arrived in 1944 with a thinner wing. It was among the fastest piston fighters low down and was sent against the V-1 flying bombs.',
      'Typhoon\'un halefi 1944\'te daha ince bir kanatla geldi. Alçak irtifada en hızlı pistonlu avcılardandı ve V-1 uçan bombalarına karşı kullanıldı.',
      'Der Nachfolger der Typhoon kam 1944 mit dünnerem Flügel. In Bodennähe gehörte er zu den schnellsten Kolbenjägern und wurde gegen die V1 eingesetzt.'),
     ('Very fast with strong guns.', 'Çok hızlı, güçlü silahlı.', 'Sehr schnell, mit starken Waffen.')),
    ('P-47D Thunderbolt', ('US Army Air Forces', 'ABD Kara Kuvvetleri Hava Kuvvetleri', 'US Army Air Forces'), ('star', 30),
     ('One of the heaviest single-engined fighters of the war, with eight .50 calibre guns. It could take heavy damage and still come home.',
      'Savaşın en ağır tek motorlu avcılarından; sekiz adet .50 kalibre makineli tüfek taşırdı. Ağır hasar alıp yine de eve dönebilirdi.',
      'Einer der schwersten einmotorigen Jäger des Krieges, mit acht Maschinengewehren Kaliber .50. Er steckte schwere Treffer ein und kam trotzdem heim.'),
     ('The toughest aircraft in the park, and the widest turner.', 'Parkın en dayanıklı uçağı; en geniş dönen de o.', 'Die zäheste Maschine im Park, mit dem weitesten Kurvenradius.')),
    ('Yak-3', ('Red Air Force', 'Kızıl Hava Kuvvetleri', 'Rote Luftflotte'), ('star', 45),
     ('Small and light, the Yak-3 of 1944 was built for one thing: fighting other fighters close to the ground.',
      'Küçük ve hafif olan 1944\'ün Yak-3\'ü tek bir iş için yapılmıştı: yere yakın irtifada başka avcılarla dövüşmek.',
      'Klein und leicht: Die Jak-3 von 1944 war für eines gebaut, den Kampf gegen andere Jäger in Bodennähe.'),
     ('Turns almost like a Zero; armour is light.', 'Neredeyse Zero kadar dar döner; zırhı hafiftir.', 'Kurvt fast wie eine Zero; die Panzerung ist leicht.')),
    ('A6M Zero', ('Imperial Japanese Navy', 'Japon İmparatorluk Donanması', 'Kaiserlich Japanische Marine'), ('rp', 1000),
     ('Mitsubishi\'s carrier fighter out-ranged and out-turned everything it met early in the Pacific war. The price was almost no armour.',
      'Mitsubishi\'nin uçak gemisi avcısı, Pasifik savaşının başında karşılaştığı her şeyden uzağa gidiyor ve daha dar dönüyordu. Bedeli, neredeyse hiç zırhının olmamasıydı.',
      'Mitsubishis Trägerjäger flog zu Beginn des Pazifikkriegs weiter und kurvte enger als alles, was ihm begegnete. Der Preis war fast keine Panzerung.'),
     ('The tightest turn in the park and the thinnest armour.', 'Parkın en dar dönüşü ve en ince zırhı.', 'Die engste Kurve im Park und die dünnste Panzerung.')),
    ('Bf 109 G', ('Luftwaffe', 'Luftwaffe', 'Luftwaffe'), ('rp', 1200),
     ('The "Gustav" was the most-built version of Messerschmitt\'s fighter, of which more than thirty thousand were made in all.',
      '"Gustav", Messerschmitt avcısının en çok üretilen sürümüydü; uçağın bütün sürümlerinden otuz binden fazla yapıldı.',
      'Die "Gustav" war die meistgebaute Version des Messerschmitt-Jägers, von dem insgesamt mehr als dreissigtausend entstanden.'),
     ('Fast, agile enough and hard-hitting.', 'Hızlı, yeterince çevik ve sert vurur.', 'Schnell, wendig genug und schlagkräftig.')),
    ('F6F Hellcat', ('US Navy', 'ABD Donanması', 'US Navy'), ('rp', 1300),
     ('The Wildcat\'s replacement reached the fleet in 1943 and scored most of the US Navy\'s air victories in the Pacific.',
      'Wildcat\'in yerine gelen uçak 1943\'te filoya katıldı ve ABD Donanması\'nın Pasifik\'teki hava zaferlerinin çoğunu kazandı.',
      'Der Nachfolger der Wildcat kam 1943 zur Flotte und errang die meisten Luftsiege der US Navy im Pazifik.'),
     ('Heavily armoured and good at everything.', 'Ağır zırhlı ve her işte iyi.', 'Stark gepanzert und in allem gut.')),
    ('Fw 190 A', ('Luftwaffe', 'Luftwaffe', 'Luftwaffe'), ('rp', 1400),
     ('Kurt Tank\'s radial-engined fighter appeared over the Channel in 1941 and outclassed the Spitfires of the day until newer marks arrived.',
      'Kurt Tank\'ın yıldız motorlu avcısı 1941\'de Manş üzerinde göründü ve yeni sürümler gelene kadar dönemin Spitfire\'larını geride bıraktı.',
      'Kurt Tanks Jäger mit Sternmotor erschien 1941 über dem Kanal und war den damaligen Spitfires überlegen, bis neuere Versionen kamen.'),
     ('The heaviest guns in the park, and fast.', 'Parkın en ağır silahları; üstelik hızlı.', 'Die stärkste Bewaffnung im Park, dazu schnell.')),
]
PL = {
    'en': dict(title='16 WW2 Fighter Aircraft You Can Fly | Operation Windfall',
               desc='Spitfire, Mustang, Zero, Bf 109, Corsair, Hellcat, Yak-3 and nine more: the sixteen WW2 fighters of Operation Windfall, their history and how each one flies in the game.',
               h1='Sixteen fighters of the Second World War',
               lede='Every aircraft in Operation Windfall is a real type from 1942 to 1945, flown by one of four sides: the United States, the Royal Air Force, the Soviet Union and captured Axis machines. Four are free. Some of the rest are bought with requisition points earned by flying or open when you have collected enough stars; the others are bought with war bonds in the supply depot.',
               game='In the game', end='Each type has its own lift, drag and stall behaviour as well as speed, turn, armour and guns, so a Zero and a Thunderbolt have to be flown in different ways.'),
    'tr': dict(title='Uçabileceğin 16 İkinci Dünya Savaşı Avcı Uçağı | Operation Windfall',
               desc='Spitfire, Mustang, Zero, Bf 109, Corsair, Hellcat, Yak-3 ve dokuz uçak daha: Operation Windfall\'daki on altı 2. Dünya Savaşı avcısı, tarihleri ve oyunda nasıl uçtukları.',
               h1='İkinci Dünya Savaşı\'nın on altı avcı uçağı',
               lede='Operation Windfall\'daki her uçak 1942–1945 arasının gerçek bir tipidir ve dört taraftan biri adına uçar: Amerika Birleşik Devletleri, Kraliyet Hava Kuvvetleri, Sovyetler Birliği ve ele geçirilen Mihver uçakları. Dördü ücretsizdir. Ötekilerin bir kısmı uçarak kazanılan tahsis puanlarıyla alınır ya da yeterince yıldız toplayınca açılır; kalanlar ikmal deposunda savaş bonosuyla alınır.',
               game='Oyunda', end='Her tipin hız, dönüş, zırh ve silahın yanında kendine özgü taşıma, sürükleme ve stall davranışı vardır; bu yüzden bir Zero ile bir Thunderbolt farklı biçimde uçurulur.'),
    'de': dict(title='16 Jagdflugzeuge des 2. Weltkriegs zum Selberfliegen | Operation Windfall',
               desc='Spitfire, Mustang, Zero, Bf 109, Corsair, Hellcat, Jak-3 und neun weitere: die sechzehn Jäger aus Operation Windfall, ihre Geschichte und wie sie sich im Spiel fliegen.',
               h1='Sechzehn Jäger des Zweiten Weltkriegs',
               lede='Jedes Flugzeug in Operation Windfall ist ein echter Typ aus den Jahren 1942 bis 1945 und fliegt für eine von vier Seiten: die Vereinigten Staaten, die Royal Air Force, die Sowjetunion und erbeutete Maschinen der Achse. Vier sind frei. Einen Teil der übrigen kaufst du mit erflogenen Zuteilungspunkten, oder sie öffnen sich mit genug Sternen; die anderen gibt es im Nachschublager gegen Kriegsanleihen.',
               game='Im Spiel', end='Jeder Typ hat neben Geschwindigkeit, Wendigkeit, Panzerung und Bewaffnung sein eigenes Verhalten bei Auftrieb, Widerstand und Strömungsabriss. Eine Zero und eine Thunderbolt wollen deshalb verschieden geflogen werden.'),
}
DE_NAMES = {'Yak-9T': 'Jak-9T', 'Yak-3': 'Jak-3'}


def planes_body(lang):
    i = LANGS.index(lang); t = PL[lang]; out = [f'<p class="lede">{t["lede"]}</p>', fig('dogfight', lang, False), '<div class="grid">']
    for name, by, how, hist, game in PLANES:
        if lang == 'de': name = DE_NAMES.get(name, name)
        cost = FREE[lang].format(TH[how[1]][i]) if how[0] == 'free' else (RP if how[0] == 'rp' else STAR)[lang].format(how[1])
        out.append(f'<div class="card"><h3 lang="en">{name}</h3><p class="by">{by[i]} · {cost}</p><p>{hist[i]}</p><p class="in"><b>{t["game"]}:</b> {game[i]}</p></div>')
    out.append('</div>'); out.append(f'<p>{t["end"]}</p>')
    out.append(f'<a class="go" href="/?lang={lang}">{UI[lang]["play"]}</a>')
    return '\n'.join(out)


# ---------------------------------------------------------------- how to play
HOWTO = {}
HOWTO['en'] = dict(
    title='How to Play: Controls and First-Flight Tips | Operation Windfall',
    desc='Keyboard, touch and gamepad controls for Operation Windfall, plus tips for dogfights, bombing and landing on the carrier.',
    h1='How to play',
    body=lambda: f"""
<p class="lede">You do not need to read anything first: a flying lesson walks you through the controls in the air, one at a time. This page is for when you want them all in one place.</p>
<h2>Keyboard</h2>
<dl class="keys">
<dt>W / S</dt><dd>Lift and lower the nose. A pilot-style option reverses this, so that pulling back climbs.</dd>
<dt>A / D</dt><dd>Bank left and right.</dd>
<dt>Space</dt><dd>Hold to fire the guns.</dd>
<dt>Shift</dt><dd>Emergency power. It overheats, so use it in bursts.</dd>
<dt>X</dt><dd>Throttle back: tighter turns, and slow enough to land.</dd>
<dt>G</dt><dd>Wheels down before you land.</dd>
<dt>B / F</dt><dd>Bombs and rockets, on sorties that carry them.</dd>
<dt>C</dt><dd>Change the view.</dd>
<dt>P</dt><dd>Pause the sortie.</dd>
</dl>
<h2>Phone and tablet</h2>
<p>Slide your left thumb anywhere on the left side of the screen to steer. On the right are FIRE, BOOST, SLOW, GEAR, BOMB and RKT for rockets, and VIEW at the top.</p>
<h2>Gamepad</h2>
<p>A gamepad works too: the left stick flies, and A or the right trigger fires.</p>
<h2>Reading the screen</h2>
<p>Amber markers are targets, red are the enemy and green is home. The compass tape at the top shows which way to turn for each of them.</p>
{fig('carrier', 'en')}
<h2>Tips for the first flights</h2>
<ul>
<li><b>Close in before you fire.</b> Most rounds fired from far away miss, and the guns overheat.</li>
<li><b>Keep your speed in the turns.</b> Pull too hard for too long and she stalls. If the stall warning shows, ease off and let the nose drop.</li>
<li><b>Turn into fighters early.</b> When the radio calls bandits behind you, keep turning rather than flying straight.</li>
<li><b>Bomb low.</b> Bring the dashed ring onto the target and release. Rockets are best for batteries and tanks.</li>
<li><b>Land slow.</b> Wheels down, hold SLOW on the approach, and touch down gently. The debrief shows your touchdown speed and sink rate.</li>
<li><b>Practise the landing.</b> The landing drill starts on the final approach every time.</li>
</ul>
<a class="go" href="/?lang=en">Take off</a>
""")
HOWTO['tr'] = dict(
    title='Nasıl Oynanır: Kontroller ve İlk Uçuş İpuçları | Operation Windfall',
    desc='Operation Windfall için klavye, dokunmatik ve oyun kolu kontrolleri; it dalaşı, bombalama ve uçak gemisine iniş için ipuçları.',
    h1='Nasıl oynanır',
    body=lambda: f"""
<p class="lede">Önceden bir şey okuman gerekmez: uçuş dersi kontrolleri havada, birer birer gösterir. Bu sayfa hepsini bir arada görmek istediğin zaman için.</p>
<h2>Klavye</h2>
<dl class="keys">
<dt>W / S</dt><dd>Burnu kaldırır ve indirir. Pilot usulü seçenek bunu ters çevirir: geri çekince tırmanırsın.</dd>
<dt>A / D</dt><dd>Sola ve sağa yatış.</dd>
<dt>Boşluk</dt><dd>Basılı tutunca silahlar ateş eder.</dd>
<dt>Shift</dt><dd>Acil güç. Motoru ısıtır; kısa kısa kullan.</dd>
<dt>X</dt><dd>Gazı keser: daha dar dönüş ve inebilecek kadar düşük hız.</dd>
<dt>G</dt><dd>İnmeden önce tekerlekleri indirir.</dd>
<dt>B / F</dt><dd>Bomba ve roket; bunları taşıyan sortilerde.</dd>
<dt>C</dt><dd>Bakışı değiştirir.</dd>
<dt>P</dt><dd>Sortiyi duraklatır.</dd>
</dl>
<h2>Telefon ve tablet</h2>
<p>Yönlendirmek için sol başparmağını ekranın sol yarısında herhangi bir yerde kaydır. Sağda ATEŞ, GÜÇ, YAVAŞ, TEKER, BOMBA ve roket için RKT düğmeleri, üstte BAKIŞ düğmesi bulunur.</p>
<h2>Oyun kolu</h2>
<p>Oyun kolu da çalışır: sol çubuk uçurur, A ya da sağ tetik ateş eder.</p>
<h2>Ekranı okumak</h2>
<p>Kehribar işaretler hedef, kırmızılar düşman, yeşil üs. Üstteki pusula şeridi her biri için hangi yöne döneceğini gösterir.</p>
{fig('carrier', 'tr')}
<h2>İlk uçuşlar için ipuçları</h2>
<ul>
<li><b>Ateş etmeden önce yaklaş.</b> Uzaktan atılan mermilerin çoğu boşa gider, silahlar da ısınır.</li>
<li><b>Dönüşlerde hızını koru.</b> Levyeyi uzun süre sert çekersen uçak stall olur. Uyarı çıkınca gevşet ve burnun düşmesine izin ver.</li>
<li><b>Avcılara erken dön.</b> Telsiz arkanda düşman olduğunu söylediğinde düz uçma, dönmeye devam et.</li>
<li><b>Alçaktan bombala.</b> Kesik çizgili halkayı hedefin üstüne getir ve bırak. Bataryalar ve tanklar için roket daha iyidir.</li>
<li><b>Yavaş in.</b> Tekerlekler aşağıda, yaklaşırken YAVAŞ ile gazı kes ve yumuşak kon. Değerlendirme teker koyma hızını ve çöküş hızını gösterir.</li>
<li><b>İnişi prova et.</b> İniş provası her seferinde son yaklaşmadan başlar.</li>
</ul>
<a class="go" href="/?lang=tr">Havalan</a>
""")
HOWTO['de'] = dict(
    title='Steuerung und Tipps für den ersten Flug | Operation Windfall',
    desc='Steuerung von Operation Windfall mit Tastatur, Touch und Gamepad, dazu Tipps für Kurvenkampf, Bombenwurf und die Landung auf dem Träger.',
    h1='Steuerung und erste Flüge',
    body=lambda: f"""
<p class="lede">Du musst vorher nichts lesen: Eine Flugstunde zeigt dir die Steuerung in der Luft, Schritt für Schritt. Diese Seite ist für den Fall, dass du alles auf einen Blick haben willst.</p>
<h2>Tastatur</h2>
<dl class="keys">
<dt>W / S</dt><dd>Nase heben und senken. Die Piloten-Einstellung kehrt das um: Ziehen bedeutet steigen.</dd>
<dt>A / D</dt><dd>Nach links und rechts rollen.</dd>
<dt>Leertaste</dt><dd>Halten, um zu feuern.</dd>
<dt>Umschalt</dt><dd>Notleistung. Sie überhitzt, also in kurzen Stössen nutzen.</dd>
<dt>X</dt><dd>Gas wegnehmen: engere Kurven und langsam genug zum Landen.</dd>
<dt>G</dt><dd>Fahrwerk raus vor der Landung.</dd>
<dt>B / F</dt><dd>Bomben und Raketen, in Einsätzen, die sie mitführen.</dd>
<dt>C</dt><dd>Sicht wechseln.</dd>
<dt>P</dt><dd>Einsatz pausieren.</dd>
</dl>
<h2>Handy und Tablet</h2>
<p>Zieh den linken Daumen irgendwo über die linke Bildschirmhälfte, um zu steuern. Rechts liegen FEUER, NOTL. für die Notleistung, LANGS., FAHRW., BOMBE und RAK für die Raketen, oben SICHT.</p>
<h2>Gamepad</h2>
<p>Ein Gamepad geht auch: Der linke Stick fliegt, A oder der rechte Trigger feuert.</p>
<h2>Die Anzeige lesen</h2>
<p>Gelbe Markierungen sind Ziele, rote der Feind, Grün ist die Heimat. Das Kompassband oben zeigt, in welche Richtung du für jedes davon drehen musst.</p>
{fig('carrier', 'de')}
<h2>Tipps für die ersten Flüge</h2>
<ul>
<li><b>Vor dem Feuern näher heran.</b> Die meisten Schüsse aus grosser Entfernung gehen daneben, und die Waffen überhitzen.</li>
<li><b>In der Kurve die Fahrt halten.</b> Wer zu lange zu hart zieht, reisst die Strömung ab. Kommt die Warnung, nachlassen und die Nase fallen lassen.</li>
<li><b>Früh auf die Jäger eindrehen.</b> Meldet der Funk Feinde hinter dir, kurve weiter und flieg nicht geradeaus.</li>
<li><b>Tief bomben.</b> Den gestrichelten Ring auf das Ziel bringen und auslösen. Für Batterien und Panzer sind Raketen besser.</li>
<li><b>Langsam landen.</b> Fahrwerk raus, im Anflug mit LANGS. das Gas wegnehmen und sanft aufsetzen. Die Nachbesprechung zeigt Aufsetzgeschwindigkeit und Sinkrate.</li>
<li><b>Die Landung üben.</b> Die Landeübung beginnt jedes Mal im Endanflug.</li>
</ul>
<a class="go" href="/?lang=de">Starten</a>
""")

PAGES = {'home': lambda l: (HOME[l], HOME[l]['body']()), 'planes': lambda l: (PL[l], planes_body(l)), 'howto': lambda l: (HOWTO[l], HOWTO[l]['body']())}


def game_ld(lang, desc):
    return {'@context': 'https://schema.org', '@type': 'VideoGame', 'name': 'Operation Windfall', 'url': SITE + '/', 'description': desc, 'inLanguage': ['en', 'tr', 'de'],
            'genre': ['Flight simulation', 'Action', 'Air combat'], 'gamePlatform': ['Web browser', 'Android'], 'installUrl': PLAY, 'applicationCategory': 'Game', 'operatingSystem': 'Any',
            'playMode': ['SinglePlayer', 'MultiPlayer'], 'numberOfPlayers': {'@type': 'QuantitativeValue', 'minValue': 1, 'maxValue': 8},
            'image': SITE + '/img/og.jpg', 'screenshot': [SITE + f'/img/shots/{s}.webp' for s in SHOTS],
            'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'USD', 'availability': 'https://schema.org/InStock'}}


def render(lang, page):
    meta, body = PAGES[page](lang); ui = UI[lang]; url = SITE + path(lang, page); e = html.escape
    alts = ''.join(f'<link rel="alternate" hreflang="{l}" href="{SITE + path(l, page)}">\n' for l in LANGS) + f'<link rel="alternate" hreflang="x-default" href="{SITE + path("en", page)}">'
    ld = [game_ld(lang, meta['desc'])] if page == 'home' else [{'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': 'Operation Windfall', 'item': SITE + path(lang, 'home')}, {'@type': 'ListItem', 'position': 2, 'name': meta['h1'], 'item': url}]}]
    nav = ''.join(f'<a href="{path(lang, p)}"{CUR if p == page else ""}>{ui["nav"][k]}</a>' for k, p in enumerate(['home', 'planes', 'howto']))
    langs = ''.join(f'<a href="{path(l, page)}" lang="{l}" hreflang="{l}">{LANG_NAME[l]}</a>' for l in LANGS if l != lang)
    crumb = '' if page == 'home' else f'<p class="crumb"><a href="{path(lang, "home")}">Operation Windfall</a> › {e(meta["h1"])}</p>'
    store = f'{PLAY}&amp;hl={lang}'
    body = re.sub(r'(<a class="go" [^>]*>[^<]*</a>)', lambda m: m.group(1) + f'<a class="go alt" href="{store}" rel="noopener">{ui["store"]}</a>', body)
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(meta['title'])}</title>
<meta name="description" content="{e(meta['desc'])}">
<link rel="canonical" href="{url}">
{alts}
<meta name="theme-color" content="#0c1210">
<link rel="icon" href="/icons/icon-192.png" sizes="192x192" type="image/png">
<link rel="apple-touch-icon" href="/icons/apple-touch-icon.png">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Operation Windfall">
<meta property="og:locale" content="{dict(en='en_US', tr='tr_TR', de='de_DE')[lang]}">
<meta property="og:title" content="{e(meta['title'])}">
<meta property="og:description" content="{e(meta['desc'])}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/img/og.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Saira+Condensed:wght@600;700&family=Saira+Stencil+One&family=Courier+Prime:wght@400;700&display=swap">
<style>{CSS}</style>
<script type="application/ld+json">{json.dumps(ld[0], ensure_ascii=False)}</script>
</head>
<body>
<nav class="top"><a class="brand" lang="en" href="{path(lang, 'home')}">Operation Windfall</a>{nav}<a href="/?lang={lang}">{ui['play']} ›</a><span class="langs" aria-label="{e(ui['other'])}">{langs}</span></nav>
<main>
{crumb}<h1>{e(meta['h1'])}</h1>
{body.strip()}
</main>
<footer><p>{ui['foot']} · <a href="/privacy">{ui['privacy']}</a> · <a href="/?lang={lang}">{ui['play']}</a> · <a href="{store}" rel="noopener">{ui['store']}</a></p></footer>
</body>
</html>
"""


if __name__ == '__main__':
    for lang in LANGS:
        for page in PAGES:
            s = SLUG[page][lang]; f = os.path.join(lang, (s or 'index') + '.html')
            os.makedirs(lang, exist_ok=True)
            with open(f, 'w', encoding='utf-8') as fh: fh.write(render(lang, page))
            print('wrote', f)
