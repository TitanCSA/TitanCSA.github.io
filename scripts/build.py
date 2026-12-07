"""Build a public, dependency-free static catalogue from curated project evidence."""
from pathlib import Path
from html import escape
from feeds import write_feeds
import json,re,shutil
from integration import (app_cards, first_sdk_check, make_manifest, python_status_wheel_details,
                         sdk_rows, write_sdk_reference, write_starter)
from go_samples import write_go_samples
from rust_samples import write_rust_samples
from catalogue import catalogue_sections, edition_cards
from registry import registry_catalogue, registry_tables, secondary_registry_rows
from render_social_previews import PREVIEWS, WIDTH as PREVIEW_WIDTH, HEIGHT as PREVIEW_HEIGHT

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'dist';BASE='https://titancsa.github.io/'
data=json.loads((ROOT/'projects.json').read_text(encoding='utf8'));projects=data['projects'];checked=data['checked']
french_copy=json.loads((ROOT/'projects.fr.json').read_text(encoding='utf8'))
assert set(french_copy['projects']) == {p['name'] for p in projects}
assert set(french_copy['categories']) == {p['category'] for p in projects}
verification_file=ROOT/'site-verification.json'
verification=json.loads(verification_file.read_text())['google_site_verification'] if verification_file.exists() else None
if verification:assert re.fullmatch(r'[A-Za-z0-9_=-]{20,200}',verification)
indexnow_key=json.loads(verification_file.read_text()).get('indexnow_key') if verification_file.exists() else None
if indexnow_key:assert re.fullmatch(r'[a-f0-9]{32}',indexnow_key)
featured={
    'interceptor':("Interceptor","Interceptor | Windows keyboard, mouse and gamepad filter","Use a single C++17 SDK to observe and transform supported physical keyboard, mouse and controller input on Windows."),
    'interceptor-keyboard-mouse':("Interceptor-Keyboard-Mouse","Interceptor Keyboard & Mouse | Per-device keyboard and mouse remapping on Windows","Distinguish physical keyboards and mice and remap input from selected devices with a Windows filter and C++17 SDK."),
    'interceptor-keyboard-mouse-read':("Interceptor-Keyboard-Mouse-READ","Interceptor Keyboard Mouse READ | Per-device keyboard and mouse input on Windows","Capture and remap keyboard and mouse input through the Windows class-read path with a signed driver and C++17 SDK."),
    'interceptor-gamepad-controller':("Interceptor-Gamepad-Controller","Interceptor Gamepad & Controller | Windows controller remapping for physical gamepads","Inspect and adjust input from compatible Windows gamepads with a controller-focused C++17 SDK, including stick curves, deadzones and button changes."),
    'vdevice':("Vdevice","Vdevice | Virtual USB keyboard, mouse and gamepad SDK for Windows","Create virtual USB devices on Windows with a C++17 SDK for descriptors, endpoints, reports and control data."),
    'interception-v2':("Interception-V2","Interception V2 | Windows keyboard and mouse driver for the original Interception C API","Evaluate legacy applications using the original Interception C SDK against TitanCSA’s independently maintained keyboard and mouse driver."),
}
featured_paths={repo:f'/projects/{slug}/' for slug,(repo,_,_) in featured.items()}
featured_paths['Titan-Audio-Link']='/guides/titan-audio-link-first-run/'
featured_paths_fr={repo:f'/fr/pilotes-entree-windows/#edition-{slug}' for slug,(repo,_,_) in featured.items()}
featured_paths_fr['Titan-Audio-Link']='/fr/micro-virtuel-titan-audio-link/'
featured_paths_fr['Interceptor']='/fr/essayer-interceptor/'
featured_paths_fr['Interceptor-Gamepad-Controller']='/fr/remapper-manette-windows/'
featured_paths_fr['Interceptor-Keyboard-Mouse']='/fr/tester-deux-claviers-windows/'
featured_paths_fr['Interceptor-Keyboard-Mouse-READ']='/fr/essayer-interceptor-read/'
featured_paths_fr['Vdevice']='/fr/souris-usb-virtuelle-vdevice/'
featured_paths_fr['Interception-V2']='/fr/migrer-interception-v2/'
first_run_paths_en={
    'interceptor-keyboard-mouse':'guides/keyboard-mouse-first-run/',
    'interceptor-gamepad-controller':'guides/gamepad-controller-first-run/',
    'vdevice':'guides/vdevice-virtual-usb-mouse/',
    'interception-v2':'guides/interception-v2-migration/',
}
featured_date='2026-11-23'
contact_path='/about/evidence/#release-contact'
release_data=json.loads((ROOT/'releases.json').read_text(encoding='utf8'))
release_date=release_data['reviewed']
commercial_checked=release_data['commercial_checked']
editions={}
for edition in release_data['editions']:
    slug=edition['slug']
    if slug in featured:
        repo,title,_=featured[slug]
        repo_url=f'https://github.com/TitanCSA/{repo}'
        overview=f'{BASE}projects/{slug}/'
    elif slug=='titan-audio-link':
        title='Titan Audio Link'
        repo_url='https://github.com/titanfyre/Titan-Audio-Link'
        overview=f'{BASE}guides/titan-audio-link-first-run/'
    else:
        raise ValueError(f'Unknown edition {slug}')
    assets={role:f'{repo_url}/releases/download/{edition["tag"]}/{filename}' for role,filename in edition['demo_files'].items()}
    primary=assets.get('installer') or assets['archive']
    editions[slug]={
        **edition,
        'name':title.split(' | ',1)[0],
        'repository':repo_url,
        'demo_url':f'{repo_url}/releases/tag/{edition["tag"]}',
        'demo_download_url':primary,
        'demo_assets':assets,
        'overview_url':overview,
        'first_run_guides':{
            'en':BASE+first_run_paths_en[slug] if slug in first_run_paths_en else overview,
            'fr':BASE.rstrip('/')+featured_paths_fr[repo_url.rsplit('/',1)[-1]],
        },
        'release_contact':{'platform':'Discord','username':'titancsa','instructions_url':BASE.rstrip('/')+contact_path},
    }
assert set(editions)==set(featured)|{'titan-audio-link'} and len(editions)==len(release_data['editions'])
editions_by_overview={edition['overview_url']:edition for edition in editions.values()}
input_editions={slug:editions[slug] for slug in featured}
integration=make_manifest(BASE,editions)
sdk_first_check_routes={
    url.removeprefix(BASE): product
    for product in integration["products"]
    for url in (product["overview_url"], *product["first_run_guides"].values())
}
integration['sdk_registry']=registry_catalogue(integration,BASE)
rust_proof_path='assets/rust-sdk-quickstarts-2026-11-26.json'
rust_quickstarts=json.loads((ROOT/rust_proof_path).read_text(encoding='utf8'))['checks']
integration['sdk_quickstarts']=rust_quickstarts
assert projects and len({p['url'].lower() for p in projects})==len(projects)
assert all(p['url'].startswith(('https://github.com/TitanCSA/','https://github.com/titanfyre/')) for p in projects)
OUT.mkdir(exist_ok=True)
for folder in ['src','assets']:
    target=OUT/('assets' if folder=='src' else folder);target.mkdir(exist_ok=True)
    for p in (ROOT/folder).iterdir():
        if p.is_file():shutil.copyfile(p,target/p.name)
write_go_samples(integration['sdk_registry'], OUT/'assets', BASE)
write_rust_samples(integration['sdk_registry'], OUT/'assets', BASE)
app_sections={row['repository'].split('/')[-1]:row['id'] for row in integration['applications']}
replacements={'PROJECT_COUNT':str(len(projects)), 'CHECKED_DATE':checked}
for quickstart in rust_quickstarts:
    key=quickstart['edition'].upper().replace('-','_')
    replacements[f'{key}_RUST_QUICKSTART_URL']=escape(quickstart['download_url'],quote=True)
for french in (False, True):
    localized_paths=featured_paths_fr if french else featured_paths
    replacements.update(catalogue_sections(projects, french_copy, localized_paths, app_sections, french=french))
replacements['RELEASE_REVIEW_DATE']=release_date
replacements['INSTALLER_SDK_ROWS_EN']=sdk_rows(integration)
replacements['INSTALLER_SDK_ROWS_FR']=sdk_rows(integration,french=True)
for product in integration["products"]:
    if wheel := product.get("python_wheel"):
        key=product["id"].upper().replace("-","_")
        replacements[f'{key}_PYTHON_WHEEL_URL']=escape(wheel['url'],quote=True)
        replacements[f'{key}_PYTHON_WHEEL_FILE']=escape(wheel['filename'])
        replacements[f'{key}_PYTHON_TESTED_DEMO']=escape(wheel['tested_demo_version'])
        if product["id"] in ("interceptor-keyboard-mouse", "interceptor-gamepad-controller"):
            for language in ("en", "fr"):
                replacements[f'{key}_PYTHON_GUIDE_{language.upper()}']=python_status_wheel_details(wheel,language)
for language in ("en", "fr"):
    links = (f'<li><a href="/{product["python_wheel"]["guide_urls"][language].removeprefix(BASE)}">'
             f'{escape(product["name"])}</a></li>'
             for product in integration["products"] if "python_wheel" in product)
    replacements[f'ARCHIVED_PYTHON_GUIDES_{language.upper()}'] = "\n".join(links)
replacements['REGISTRY_TABLES_EN']=registry_tables(integration['sdk_registry'],rust_quickstarts=rust_quickstarts)
replacements['REGISTRY_TABLES_FR']=registry_tables(integration['sdk_registry'],french=True,rust_quickstarts=rust_quickstarts)
browser_package=next(row for row in integration['sdk_registry'] if row['name']=='browser-control-sdk')
replacements['BROWSER_PYPI_URL']=escape(browser_package['package_url'],quote=True)
replacements['BROWSER_PYPI_INSTALL']=escape(browser_package['install_command'])
managed_package=next(row for row in integration['sdk_registry'] if row['name']=='Interceptor.MultiLang')
replacements['INTERCEPTOR_MANAGED_INSTALL']=escape(managed_package['install_command'])
for lang in ('en', 'fr'):
    replacements[f'APP_CARDS_{lang.upper()}']=app_cards(integration, lang)
    replacements[f'APP_MORE_{lang.upper()}']=app_cards(integration, lang, more=True)
    directory_entries=[]
    for app in integration['applications']:
        if listings:=app.get('directory_listings'):
            links=' · '.join(f'<a href="{escape(entry["url"],quote=True)}">{escape(entry["name"])}</a>'
                             for entry in listings)
            app_url=f'{integration["first_run_guides"][lang]}#{app["id"]}'
            directory_entries.append(f'<li><a href="{app_url}">{escape(app["name"])}</a> · {links}</li>')
    replacements[f'APPLICATION_DIRECTORY_LISTINGS_{lang.upper()}']='\n'.join(directory_entries)
    template='installation-activation-fr.yml' if lang=='fr' else 'installation-activation.yml'
    replacements[f'SUPPORT_ISSUE_FORMS_{lang.upper()}']=''.join(
        f'<li><a href="{e["repository"]}/issues/new?template={template}">{escape(e["name"])}</a></li>'
        for e in editions.values()
    )
replacements['COMMERCIAL_CHECK_DATE']=commercial_checked
replacements['OTHER_SDK_REGISTRY_ROWS']=secondary_registry_rows(integration['sdk_registry'],input_editions)
replacements['OTHER_SDK_REGISTRY_ROWS_FR']=secondary_registry_rows(integration['sdk_registry'],input_editions,french=True)
for row in integration['sdk_registry']:
    if row['edition']=='vdevice' and row['ecosystem'] in ('maven','packagist','rubygems'):
        key='VDEVICE_'+row['ecosystem'].upper()+'_COMMAND'
        replacements[key]=escape(row.get('dependency_xml',row['install_command']))
    if row['edition']=='interceptor' and row['ecosystem']=='maven':
        replacements['COMBINED_JAVA_TYPE']=escape(row['first_check']['sdk_type'])
for slug, edition in editions.items():
    key=slug.upper().replace('-','_')
    replacements[f'{key}_DEMO_URL']=escape(edition['demo_download_url'],quote=True)
    replacements[f'{key}_DEMO_NOTES_URL']=escape(edition['demo_url'],quote=True)
    replacements[f'{key}_DEMO_VERSION']=escape(edition['demo'])
    replacements[f'{key}_DEMO_TAG']=escape(edition['tag'],quote=True)
    for role, url in edition['demo_assets'].items():
        replacements[f'{key}_{role.upper()}_URL']=escape(url,quote=True)
audio_verified=next(row["demo"].get("installer_verification_url") for row in integration["products"]
                    if row["id"]=="titan-audio-link")
audio_proof_link=escape(audio_verified.removeprefix(BASE),quote=True) if audio_verified else ""
replacements["AUDIO_HVCI_EN"]=(f'<p>The driver and installers also passed setup and removal with Windows Memory Integrity enabled. '
                               f'<a href="/{audio_proof_link}">See the second test</a>.</p>' if audio_proof_link else "")
replacements["AUDIO_HVCI_FR"]=(f'<p>Le pilote a aussi été installé et retiré avec l’intégrité de la mémoire de Windows activée. '
                               f'<a href="/{audio_proof_link}">Voir le deuxième essai</a>.</p>' if audio_proof_link else "")
replacements['RELEASE_COMPARISON_CARDS_EN']=edition_cards(editions.values(),projects,french_copy,BASE)
replacements['RELEASE_COMPARISON_CARDS_FR']=edition_cards(editions.values(),projects,french_copy,BASE,french=True)
demo_check_groups=[]
for slug,edition in editions.items():
    label=escape(f'{edition["name"]} · {edition["tag"]}')
    options='\n'.join(
        f'<option value="{slug}:{role}" data-sha256="{edition["demo_asset_sha256"][role]}"'
        f' data-download="{escape(edition["demo_assets"][role])}">{escape(filename)}</option>'
        for role,filename in edition['demo_files'].items()
    )
    demo_check_groups.append(f'<optgroup label="{label}">\n{options}\n</optgroup>')
replacements['DEMO_CHECK_OPTIONS']='\n'.join(demo_check_groups)
pages={
 '':('TitanCSA — Windows tools, device SDKs and practical guides','Find Windows input tools, virtual devices, diagnostics and SDKs by workflow. Clear first-run guides, project licences, public evidence and known limits.','index.html'),
 'fr/':('TitanCSA — Outils Windows, pilotes et SDK','Trouve ton outil Windows par usage. Chaque fiche explique son rôle et le premier essai, avec les liens vers les démos et les SDK.','index-fr.html'),
 'guides/first-run/':('A first Windows tool run without an input driver — TitanCSA','Start with Browser Control SDK, read-only Driver Readiness Inspector or offline fixture validation. Prerequisites, exact steps and expected results.','guides/first-run.html'),
 'fr/essayer-sans-pilote/':('Essayer un outil Windows sans installer de pilote — TitanCSA','Huit outils à essayer avec des étapes courtes, des captures et le résultat à vérifier.','guides/first-run-fr.html'),
 'guides/choose-input/':('Input interception or virtual devices? Choose the Windows path — TitanCSA','Compare physical-device filters, virtual USB creation and diagnostics. Match the SDK edition, device contract and observation path before a live test.','guides/choose-input.html'),
 'guides/read-benchmarks/':('How to read Windows input latency benchmarks — TitanCSA','Understand QPC endpoints, HID/Raw Input/XInput/WinMM receiver contracts, warm-up, tails, invalid runs and the difference between virtual and physical latency.','guides/read-benchmarks.html'),
 'guides/vdevice-virtual-usb-mouse/':('Create a virtual USB mouse on Windows with Vdevice — TitanCSA','Try a signed Windows 10/11 virtual USB mouse. Follow the mouse panel, verify movement and find the C++ example.','guides/vdevice-virtual-usb-mouse.html'),
 'guides/autohotkey-remap-second-keyboard/':('Remap a second keyboard with AutoHotkey v2 on Windows — TitanCSA','Remap A to B on one selected keyboard. Download the AutoHotkey v2 script and compare results on both keyboards.','guides/autohotkey-remap-second-keyboard.html'),
 'guides/windows-input-release-compare/':('Compare Windows input and audio drivers — TitanCSA','Compare signed Windows demos. Choose Interceptor, Vdevice, Interception V2 or Titan Audio Link and follow the matching setup guide.','guides/windows-input-release-compare.html'),
 'guides/release-activation-help/':('Install and activate a TitanCSA Windows Release — error help','Resolve missing activation interfaces, invalid keys and HTTPS failures. Find the correct Windows Release ZIP, SDK and driver version.','guides/release-activation-help.html'),
 'guides/interception-v2-migration/':('Migrate an Interception application to Interception V2 — TitanCSA','Migrate an application using interception.dll, check x86 or x64 library compatibility and list keyboard and mouse hardware IDs.','guides/interception-v2-migration.html'),
 'fr/migrer-interception-v2/':('Migrer une application vers Interception V2 sous Windows — TitanCSA','Installe la démo du pilote clavier et souris, essaie ton application existante, puis trouve les fichiers SDK Interception x86 et x64.','guides/interception-v2-migration-fr.html'),
 'guides/installer-and-sdk/':('Installer, driver and SDK on Windows — TitanCSA','Understand what to install first, when to download the SDK and how to run a verified first check.','guides/installer-and-sdk.html'),
 'fr/installeur-et-sdk/':('Installateur, pilote et SDK sous Windows — TitanCSA','Choisis le bon téléchargement Windows. Essaie la démo ou compile un premier test SDK.','guides/installer-and-sdk-fr.html'),
 'guides/windows-input-sdk-packages/':('Install Windows input SDK packages for Python, Node.js, .NET, PowerShell, Go, Rust and C++ — TitanCSA','Find verified packages for Interceptor, Vdevice and Interception V2 in PyPI, npm, PowerShell Gallery, NuGet, Go and crates.io. Match the SDK to the installed Windows driver.','guides/windows-input-sdk-packages.html'),
 'guides/windows-input-sdk-java-php-ruby/':('Java, PHP and Ruby SDKs for Windows input drivers — TitanCSA','Find the verified Maven Central, Packagist and RubyGems bindings for Interceptor, Vdevice and Interception V2, with Windows and runtime prerequisites.','guides/windows-input-sdk-java-php-ruby.html'),
 'fr/sdk-java-php-ruby/':('SDK TitanCSA pour Java, PHP et Ruby sous Windows','Choisis le paquet et le pilote Windows de la même édition. Retrouve les versions, les commandes et les premiers appels.','guides/windows-input-sdk-java-php-ruby-fr.html'),
 'fr/remapper-manette-windows/':('Tester et remapper une manette sous Windows — TitanCSA','Installe la démo Interceptor Gamepad & Controller, vérifie la réponse de ta manette et essaie un exemple de zone morte du stick.','guides/gamepad-controller-first-run-fr.html'),
 'guides/gamepad-controller-first-run/':('Test and remap a physical gamepad on Windows — TitanCSA','Identify HID, XUSB, XInputHID or GIP input, use the signed controller demo and try the C++ stick deadzone example.','guides/gamepad-controller-first-run.html'),
 'guides/keyboard-mouse-first-run/':('Identify two keyboards on Windows with Interceptor Keyboard & Mouse — TitanCSA','Install the signed demo and use the input viewer to tell two keyboards apart before changing any mapping.','guides/keyboard-mouse-first-run.html'),
 'guides/windows-raw-input-or-read/':('Raw Input or Interceptor READ for two keyboards on Windows?','Identify two keyboards inside a Windows app with Raw Input, or remap one physical keyboard across apps with Interceptor READ. Follow a C++17 example.','guides/windows-raw-input-or-read.html'),
 'fr/raw-input-ou-interceptor-read/':('Raw Input ou Interceptor READ pour deux claviers sous Windows ?','Identifie deux claviers dans ton application avec Raw Input ou remappe un seul clavier dans les autres applications avec Interceptor READ.','guides/windows-raw-input-or-read-fr.html'),
 'fr/essayer-interceptor-read/':('Essayer Interceptor Keyboard Mouse READ sous Windows','Installe la démo signée et identifie un clavier ou une souris dans le visualiseur.','guides/interceptor-keyboard-mouse-read-fr.html'),
 'fr/essayer-interceptor/':('Essayer Interceptor avec un clavier, une souris ou une manette Windows','Installe la démo signée d’Interceptor. Vérifie les entrées dans le visualiseur ou compile le premier test du SDK C++.','guides/interceptor-first-run-fr.html'),
 'fr/tester-deux-claviers-windows/':('Identifier deux claviers sous Windows avec Interceptor Keyboard & Mouse — TitanCSA','Installe la démo signée et repère quel clavier envoie la touche dans le visualiseur.','guides/keyboard-mouse-first-run-fr.html'),
 'guides/titan-audio-link-first-run/':('Route Windows playback to a virtual microphone — Titan Audio Link','Download the signed Titan Audio Link demo, verify a stereo virtual audio pair on Windows 11, and find the matching commercial package.','guides/titan-audio-link-first-run.html'),
 'fr/micro-virtuel-titan-audio-link/':('Titan Audio Link · Envoyer le son vers un micro virtuel Windows','Installe la démo signée de Titan Audio Link. Teste la sortie et le micro virtuels, puis relie deux applications Windows.','guides/titan-audio-link-first-run-fr.html'),
 'guides/titan-audio-link-obs/':('Send Windows app audio to OBS through a virtual microphone — Titan Audio Link','Install the Titan Audio Link demo, select its recording endpoint in OBS Studio, and verify the virtual cable with the included test tone.','guides/titan-audio-link-obs.html'),
 'fr/audio-application-obs/':('Envoyer le son d’une application Windows dans OBS avec Titan Audio Link','Ajoute le micro virtuel Titan Audio Link à une scène OBS Studio. Vérifie le trajet du son avec le signal de la démo signée.','guides/titan-audio-link-obs-fr.html'),
 'guides/verify-windows-driver-package/':('Verify a Windows demo download before installation — TitanCSA','Check the SHA-256 of a demo installer, ZIP or SDK in your browser. The file stays on your computer. Includes a Windows driver signature walkthrough.','guides/verify-windows-driver-package.html'),
 'fr/verifier-pilote-windows/':('Vérifier un téléchargement de démo Windows — TitanCSA','Vérifie l’empreinte SHA-256 d’un installateur, ZIP ou SDK dans ton navigateur. Le fichier reste sur ton ordinateur. Exemple de signature avec Vdevice.','guides/verify-windows-driver-package-fr.html'),
 'guides/vdevice-custom-hid-test/':('Test a custom virtual USB HID with Vdevice and hidapitester — TitanCSA','Create a vendor-defined virtual USB HID, read and return exact report bytes with hidapitester, and verify device removal on Windows.','guides/vdevice-custom-hid-test.html'),
 'fr/installer-sdk-windows/':('Installer les SDK d’entrée Windows · Python, Node.js, C++, .NET, PowerShell, Go et Rust','Retrouvez les paquets vérifiés pour Interceptor, Vdevice et Interception V2. Commandes d’installation, versions et pilote Windows signé à associer.','guides/windows-input-sdk-packages-fr.html'),
 'fr/activation-release/':('Installer et activer une édition Release TitanCSA sous Windows','Résoudre les erreurs d’activation de Vdevice et Interceptor, vérifier les versions du pilote et du SDK et préparer un rapport de support.','guides/release-activation-fr.html'),
 'fr/souris-usb-virtuelle-vdevice/':('Créer une souris USB virtuelle sous Windows avec Vdevice','Installez la démo Vdevice signée, créez la souris USB virtuelle et testez le déplacement relatif avec le panneau et l’exemple C++.','guides/vdevice-virtual-usb-mouse-fr.html'),
 'fr/remapper-deuxieme-clavier-autohotkey/':('Remapper un deuxième clavier avec AutoHotkey v2 sous Windows','Téléchargez AutoHotInterceptor et un script AutoHotkey v2 pour remapper A vers B sur un seul des deux claviers.','guides/autohotkey-remap-second-keyboard-fr.html'),
 'about/evidence/':('About TitanCSA projects, evidence and support','Understand TitanCSA project evidence, separate SDK and driver licences, engineering previews, known issues, support and private vulnerability reporting.','about/evidence.html'),
 'fr/aide-et-verifications/':('Aide, tests et vérifications des pilotes Windows — TitanCSA','Retrouve les rapports d’installation, vérifie ton téléchargement et signale un problème d’installation ou d’activation du bon projet TitanCSA.','about/evidence-fr.html'),
 'fr/pilotes-entree-windows/':('Pilotes Windows pour clavier, souris, manette et audio | TitanCSA','Compare les démos signées pour clavier, souris, manette, USB virtuel et audio. Retrouve les guides d’Interceptor, Vdevice, Interception V2 et Titan Audio Link.','guides/windows-input-fr.html')}
for slug,(_,title,description) in featured.items():
    pages[f'projects/{slug}/']=(title,description,f'projects/{slug}.html')
updated={'','guides/choose-input/','fr/pilotes-entree-windows/',*(f'projects/{slug}/' for slug in featured)}
demo_guides={'guides/vdevice-virtual-usb-mouse/','guides/autohotkey-remap-second-keyboard/','guides/vdevice-custom-hid-test/','fr/souris-usb-virtuelle-vdevice/','fr/remapper-deuxieme-clavier-autohotkey/'}
release_guides={'guides/installer-and-sdk/','fr/installeur-et-sdk/','guides/windows-input-release-compare/','guides/release-activation-help/','guides/interception-v2-migration/','guides/windows-input-sdk-packages/','guides/windows-input-sdk-java-php-ruby/','guides/gamepad-controller-first-run/','fr/remapper-manette-windows/','guides/titan-audio-link-first-run/','fr/micro-virtuel-titan-audio-link/','guides/verify-windows-driver-package/','fr/activation-release/','fr/installer-sdk-windows/'}
translations=(
    {'en':'','fr':'fr/'},
    {'en':'about/evidence/','fr':'fr/aide-et-verifications/'},
    {'en':'guides/installer-and-sdk/','fr':'fr/installeur-et-sdk/'},
    {'en':'guides/first-run/','fr':'fr/essayer-sans-pilote/'},
    {'en':'guides/release-activation-help/','fr':'fr/activation-release/'},
    {'en':'guides/windows-input-sdk-packages/','fr':'fr/installer-sdk-windows/'},
    {'en':'guides/windows-input-sdk-java-php-ruby/','fr':'fr/sdk-java-php-ruby/'},
    {'en':'guides/windows-input-release-compare/','fr':'fr/pilotes-entree-windows/'},
    {'en':'guides/vdevice-virtual-usb-mouse/','fr':'fr/souris-usb-virtuelle-vdevice/'},
    {'en':'guides/autohotkey-remap-second-keyboard/','fr':'fr/remapper-deuxieme-clavier-autohotkey/'},
    {'en':'guides/titan-audio-link-first-run/','fr':'fr/micro-virtuel-titan-audio-link/'},
    {'en':'guides/titan-audio-link-obs/','fr':'fr/audio-application-obs/'},
    {'en':'guides/gamepad-controller-first-run/','fr':'fr/remapper-manette-windows/'},
    {'en':'projects/interceptor/','fr':'fr/essayer-interceptor/'},
    {'en':'projects/interceptor-keyboard-mouse-read/','fr':'fr/essayer-interceptor-read/'},
    {'en':'guides/windows-raw-input-or-read/','fr':'fr/raw-input-ou-interceptor-read/'},
    {'en':'guides/keyboard-mouse-first-run/','fr':'fr/tester-deux-claviers-windows/'},
    {'en':'guides/interception-v2-migration/','fr':'fr/migrer-interception-v2/'},
    {'en':'guides/verify-windows-driver-package/','fr':'fr/verifier-pilote-windows/'},
)
reviewed={
    **dict.fromkeys(updated,featured_date),
    **dict.fromkeys(demo_guides | {'','fr/pilotes-entree-windows/','projects/vdevice/','projects/interceptor-keyboard-mouse/','projects/interceptor-gamepad-controller/','about/evidence/','guides/read-benchmarks/'},'2026-11-24'),
    **dict.fromkeys(release_guides | {'','guides/choose-input/','about/evidence/',*(f'projects/{slug}/' for slug in editions)},release_date),
    **dict.fromkeys({'guides/first-run/','fr/essayer-sans-pilote/','guides/windows-input-sdk-packages/','guides/windows-input-sdk-java-php-ruby/','guides/gamepad-controller-first-run/','guides/release-activation-help/','fr/activation-release/','fr/installer-sdk-windows/'},'2026-11-25'),
    **dict.fromkeys({'guides/windows-input-release-compare/','fr/pilotes-entree-windows/','guides/titan-audio-link-first-run/',*(f'projects/{slug}/' for slug in editions)},max(commercial_checked,release_date)),
    'fr/micro-virtuel-titan-audio-link/':'2026-11-26',
    'guides/release-activation-help/':'2026-11-27',
    'about/evidence/':'2026-11-26',
    'fr/activation-release/':'2026-11-27',
}
release_terms='<p><strong><a href="/about/evidence/#release-contact">Version without the one-hour demo limit</a></strong> · Add <strong>titancsa</strong> on Discord and message the project name.</p>'
publisher={
    '@type':'Organization', '@id':BASE+'#publisher', 'name':'TitanCSA', 'url':BASE,
    'sameAs':['https://github.com/TitanCSA'],
}

published_dates={route:'2026-11-25' for route in ('fr/installer-sdk-windows/','guides/installer-and-sdk/','fr/installeur-et-sdk/','fr/essayer-sans-pilote/','fr/sdk-java-php-ruby/')}
published_dates['fr/remapper-manette-windows/']='2026-11-26'
published_dates['fr/verifier-pilote-windows/']='2026-11-26'
published_dates['fr/migrer-interception-v2/']='2026-11-26'
published_dates['fr/aide-et-verifications/']='2026-11-26'
published_dates['fr/essayer-interceptor/']='2026-11-26'
published_dates.update(dict.fromkeys(('guides/keyboard-mouse-first-run/','fr/tester-deux-claviers-windows/'),'2026-11-26'))
published_dates.update(dict.fromkeys(('guides/titan-audio-link-obs/','fr/audio-application-obs/'),'2026-11-27'))
reviewed.update(published_dates)
reviewed.update(dict.fromkeys(('guides/vdevice-virtual-usb-mouse/',
                               'fr/souris-usb-virtuelle-vdevice/', 'guides/interception-v2-migration/'), '2026-11-25'))
reviewed.update(dict.fromkeys((
    '', 'fr/', 'fr/pilotes-entree-windows/', 'projects/interception-v2/', 'guides/interception-v2-migration/',
    'guides/windows-input-sdk-packages/', 'fr/installer-sdk-windows/',
    'guides/windows-input-sdk-java-php-ruby/', 'fr/sdk-java-php-ruby/',
    'guides/titan-audio-link-first-run/', 'fr/micro-virtuel-titan-audio-link/', 'guides/gamepad-controller-first-run/',
    'guides/verify-windows-driver-package/', 'fr/installeur-et-sdk/', 'fr/souris-usb-virtuelle-vdevice/',
), '2026-11-26'))
reviewed.update(dict.fromkeys((
    '', 'fr/', 'about/evidence/', 'fr/aide-et-verifications/', 'guides/release-activation-help/', 'fr/activation-release/',
    'guides/windows-input-release-compare/',
    'fr/pilotes-entree-windows/', 'guides/verify-windows-driver-package/', 'fr/verifier-pilote-windows/',
    'guides/installer-and-sdk/', 'fr/installeur-et-sdk/',
    'guides/first-run/', 'fr/essayer-sans-pilote/', 'guides/windows-input-sdk-packages/', 'fr/installer-sdk-windows/',
    'guides/vdevice-virtual-usb-mouse/', 'fr/souris-usb-virtuelle-vdevice/', 'guides/vdevice-custom-hid-test/', 'projects/vdevice/',
    'guides/interception-v2-migration/', 'fr/migrer-interception-v2/', 'projects/interception-v2/',
    'guides/keyboard-mouse-first-run/', 'fr/tester-deux-claviers-windows/', 'projects/interceptor-keyboard-mouse/',
    'guides/gamepad-controller-first-run/', 'fr/remapper-manette-windows/', 'projects/interceptor-gamepad-controller/',
    'guides/titan-audio-link-first-run/', 'fr/micro-virtuel-titan-audio-link/',
), '2026-11-27'))

read_pages=('projects/interceptor-keyboard-mouse-read/', 'fr/essayer-interceptor-read/')
read_guides=('guides/windows-raw-input-or-read/', 'fr/raw-input-ou-interceptor-read/')
published_dates.update(dict.fromkeys(read_pages, '2026-12-01'))
published_dates.update(dict.fromkeys(read_guides, '2026-12-07'))
reviewed.update(dict.fromkeys(read_pages + read_guides, '2026-12-07'))


def render(title,description,path,body,article=False):
    canonical=BASE+path
    language='fr' if path.startswith('fr/') else 'en'
    schema={'@context':'https://schema.org','@type':'TechArticle' if article else 'WebSite','name':title,'description':description,'url':canonical,'inLanguage':language,'publisher':publisher}
    if article:
        published='2026-11-24' if path in demo_guides | release_guides else featured_date if path.startswith(('projects/','fr/')) else '2026-11-18'
        modified=reviewed.get(path,checked)
        schema.update(datePublished=published_dates.get(path,published),dateModified=modified,author={'@id':publisher['@id']})
    schemas=[schema]
    if edition := editions_by_overview.get(canonical):
        package={
            '@context':'https://schema.org','@type':'SoftwareApplication',
            'url':canonical,'description':edition['use'],
            'applicationCategory':'MultimediaApplication' if edition['slug']=='titan-audio-link' else 'DeveloperApplication',
            'operatingSystem':'Microsoft Windows x64',
            'publisher':{'@id':publisher['@id']},
        }
        minimum_build=edition['setup_requirements']['windows_10_minimum_build']
        demo={
            **package,'@id':canonical+'#demo','name':edition['name']+' Demo',
            'softwareVersion':edition['demo'],'downloadUrl':edition['demo_download_url'],
            'releaseNotes':edition['demo_url'],'isAccessibleForFree':True,
            'operatingSystem':f'Windows 10 x64 from build {minimum_build} or Windows 11 x64',
        }
        release={
            **package,'@id':canonical+'#release','name':edition['name']+' Release',
            'softwareVersion':edition['commercial']['package_version'],
            'acquireLicensePage':edition['release_contact']['instructions_url'],'isAccessibleForFree':False,
        }
        schema['about']=[{'@id':demo['@id']},{'@id':release['@id']}]
        schemas.extend((demo,release))
    if path in ('','fr/'):
        name='Catalogue public TitanCSA' if language=='fr' else 'TitanCSA public project catalogue'
        schemas.append({'@context':'https://schema.org','@type':'ItemList','name':name,'numberOfItems':len(projects),'itemListElement':[{'@type':'ListItem','position':i,'name':p['name'],'url':p['url']} for i,p in enumerate(projects,1)]})
    structured=''.join('<script type="application/ld+json">'+json.dumps(s,ensure_ascii=True).replace('<','\\u003c')+'</script>' for s in schemas)
    if path in pages:
        structured+='<link rel="describedby" href="/llms.txt">'
    localized=next((variants for variants in translations if path in variants.values()),None)
    if localized:
        structured+=''.join(f'<link rel="alternate" hreflang="{lang}" href="{BASE}{route}">' for lang,route in localized.items())
    if path in ('','fr/','guides/installer-and-sdk/','fr/installeur-et-sdk/','guides/first-run/','fr/essayer-sans-pilote/') or path.startswith('projects/'):
        structured+=f'<link rel="alternate" type="application/json" href="{BASE}integration.json" title="SDK integration manifest">'
    if path in pages:
        feed_title,feed_path=('Guides TitanCSA','fr/rss.xml') if language=='fr' else ('TitanCSA guides','rss.xml')
        structured+=f'<link rel="alternate" type="application/rss+xml" title="{feed_title}" href="{BASE}{feed_path}">'
    if not path and verification:structured+='<meta name="google-site-verification" content="'+escape(verification,quote=True)+'">'
    skip_label,nav_label,theme_text=(
        ('Aller au contenu','Navigation principale','Mode sombre')
        if language=='fr' else ('Skip to content','Main navigation','Dark mode')
    )
    nav_links=(
        '<a href="/fr/#projects">Projets</a><a href="/fr/essayer-sans-pilote/">Premiers pas</a><a class="optional" href="/fr/pilotes-entree-windows/">Pilotes</a><a class="optional" href="/fr/aide-et-verifications/">Assistance</a>'
        if language=='fr' else
        '<a href="/#projects">Projects</a><a href="/guides/first-run/">Get started</a><a class="optional" href="https://titancsa.github.io/TitanCSA-Benchmarks/">Benchmarks</a><a class="optional" href="/about/evidence/">Evidence &amp; support</a>'
    )
    alternate_language='en' if language=='fr' else 'fr'
    alternate_path=(localized or {'en':'','fr':'fr/'})[alternate_language]
    alternate_label='English' if language=='fr' else 'Français'
    nav_links+=f'<a href="/{alternate_path}" lang="{alternate_language}">{alternate_label}</a>'
    image_path='assets/social.png'
    image_alt='TitanCSA'
    if preview:=PREVIEWS.get(path):
        image_path=f'assets/social-{preview[0]}.png'
        image_alt=f'{preview[1]}. {preview[2]}'
    if language=='fr':
        footer_text='Documentation maintenue avec l’aide de l’IA. Consulte les licences et les conditions d’essai de chaque projet. TitanCSA publie ce catalogue.'
        footer_label='Pied de page'
        support_link='/fr/aide-et-verifications/'
        support_label,sdk_label,source_label='Aide et vérifications','Paquets SDK','Code du site'
    else:
        footer_text='Documentation maintained with AI assistance. Individual project licences and tested limits apply. This is a publisher-operated catalogue.'
        footer_label='Footer'
        support_link='/about/evidence/'
        support_label,sdk_label,source_label='About &amp; support','SDK packages','Website source'
    home_path='/fr/' if language=='fr' else '/'
    main=f'<main id="main" tabindex="-1" class="wrap article">{body}</main>' if article else f'<main id="main" tabindex="-1">{body}</main>'
    return f'''<!doctype html><html lang="{language}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}</title><meta name="description" content="{escape(description,quote=True)}"><link rel="canonical" href="{canonical}"><meta name="robots" content="index,follow,max-image-preview:large"><meta name="theme-color" content="#194fd1"><link rel="icon" type="image/svg+xml" href="/assets/icon.svg"><link rel="stylesheet" href="/assets/site.css"><meta property="og:type" content="{'article' if article else 'website'}"><meta property="og:site_name" content="TitanCSA"><meta property="og:title" content="{escape(title,quote=True)}"><meta property="og:description" content="{escape(description,quote=True)}"><meta property="og:url" content="{canonical}"><meta property="og:image" content="{BASE}{image_path}"><meta property="og:image:alt" content="{escape(image_alt,quote=True)}"><meta property="og:image:width" content="{PREVIEW_WIDTH}"><meta property="og:image:height" content="{PREVIEW_HEIGHT}"><meta name="twitter:card" content="summary_large_image">{structured}<script src="/assets/catalogue.js" defer></script></head><body><a class="skip" href="#main">{skip_label}</a><header class="header"><div class="wrap"><a class="brand" href="{home_path}"><span class="brand-mark" aria-hidden="true">T</span>TitanCSA</a><nav class="nav" aria-label="{nav_label}">{nav_links}<button type="button" class="theme-toggle" data-theme-toggle hidden aria-pressed="false">{theme_text}</button></nav></div></header>{main}<footer class="footer"><div class="wrap"><p>© 2026 TitanCSA. {footer_text}</p><nav aria-label="{footer_label}"><a href="{support_link}">{support_label}</a><a href="https://github.com/TitanCSA/TitanCSA">GitHub</a><a href="https://github.com/TitanCSA/sdk-packages">{sdk_label}</a><a href="https://github.com/TitanCSA/TitanCSA.github.io">{source_label}</a></nav></div></footer></body></html>'''
for path,(title,description,source) in pages.items():
    body=(ROOT/'content'/source).read_text(encoding='utf8')
    for key,value in replacements.items():body=body.replace('{{'+key+'}}',value)
    if edition := editions_by_overview.get(BASE+path):
        sections=(
            '<nav aria-label="Project sections"><a href="#first-steps">First steps</a> · '
            '<a href="#first-sdk-check">Develop</a> · '
            '<a href="https://github.com/TitanCSA/sdk-packages/blob/main/CONTRIBUTING.md">Maintain</a></nav>'
        )
        assert body.count('{{PROJECT_START_LINKS}}')==1,path
        body=body.replace('{{PROJECT_START_LINKS}}',sections)
    if path.startswith('projects/'):
        slug=path.split('/')[1]
        edition=editions[slug]
        package_check=escape(edition.get('commercial_checked',commercial_checked))
        demo_assets=edition['demo_assets']
        downloads=' · '.join(f'<a href="{demo_assets[role]}">{label}</a>'
                             for role,label in [('console_installer','Console installer'),('driver','Signed driver ZIP'),('archive','Complete demo ZIP'),
                                                ('examples','Examples ZIP'),('sdk','SDK source ZIP'),('checksums','SHA-256 checksums')]
                             if role in demo_assets)
        links=(
            f'<p>Commercial package <strong>{escape(edition["commercial"]["package_version"])}</strong> contains signed driver '
            f'<strong>{escape(edition["commercial"]["driver_version"])}</strong>. Package record checked {package_check}.</p>'
            f'<p>Signed demo <a href="{edition["demo_url"]}">{escape(edition["tag"])} release notes</a> · {downloads}.</p><p>'
            '<a href="/guides/windows-input-release-compare/">Compare editions</a> · '
            '<a href="/guides/release-activation-help/">Installation and activation help</a>.</p>'
        )
        label='Download demo installer' if 'installer' in demo_assets else 'Download demo ZIP'
        body=body.replace('{{DEMO_DOWNLOAD_URL}}',edition['demo_download_url']).replace('{{DEMO_DOWNLOAD_LABEL}}',label)
        body=body.replace('{{RELEASE_TERMS}}',release_terms).replace('{{RELEASE_DETAILS}}',links)
    if product := sdk_first_check_routes.get(path):
        language='fr' if path.startswith('fr/') else 'en'
        body+=first_sdk_check(product,integration['starter_zip_url'],language)
    assert '{{' not in body
    target=OUT/path/'index.html';target.parent.mkdir(parents=True,exist_ok=True);target.write_text(render(title,description,path,body,path not in ('','fr/')),encoding='utf8')
(OUT/'404.html').write_text(render('Page not found — TitanCSA','Find the TitanCSA project catalogue and first-run guides.','404.html','<h1>Page not found.</h1><p>The address may have changed. <a href="/">Open the project catalogue</a> or <a href="/guides/first-run/">read the first-run guide</a>.</p>',True).replace('index,follow,max-image-preview:large','noindex,follow'),encoding='utf8')
urls=''.join(f'<url><loc>{BASE+path}</loc><lastmod>{reviewed.get(path,checked)}</lastmod></url>' for path in pages)
(OUT/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+urls+'</urlset>',encoding='utf8')
(OUT/'sitemap.txt').write_text(''.join(BASE+path+'\n' for path in pages),encoding='utf8',newline='\n')
write_feeds(OUT, BASE, pages, reviewed, published_dates, checked)
search_robots=['OAI-SearchBot','Claude-SearchBot','Claude-User']
(OUT/'robots.txt').write_text(
    'User-agent: *\nAllow: /\n\n'
    + ''.join(f'User-agent: {bot}\n' for bot in search_robots)
    + 'Allow: /\n\nSitemap: '+BASE+'sitemap.xml\nSitemap: '+BASE+'TitanCSA-Benchmarks/sitemap.xml\n',
    encoding='utf8',
)
(OUT/'integration.json').write_text(json.dumps(integration,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
shutil.copyfile(ROOT/'integration.schema.json', OUT/'integration.schema.json')
(OUT/'releases.json').write_text(
    json.dumps({'reviewed':release_date,'commercial_checked':commercial_checked,'editions':list(editions.values())},ensure_ascii=False,indent=2)+'\n',
    encoding='utf8',
)
reference_links=['# TitanCSA','', '> Official documentation for TitanCSA Windows applications, signed driver demos and developer SDKs.', '',
    'Start with the product guide and match the demo and SDK to the same edition. The integration manifest gives exact file hashes, SDK versions, installation commands and expected test results.',
    '',
    '## Start here','',
    f'- [Project catalogue]({BASE})',
    f'- [Catalogue des projets en français]({BASE}fr/)',
    f'- [SDK integration manifest with Windows requirements, driver conflicts and test commands]({BASE}integration.json)',
    f'- [Integration JSON schema]({BASE}integration.schema.json)',
    f'- [Windows driver and SDK quick reference in Markdown]({BASE}guides/installer-and-sdk/quick-reference.md)',
    f'- [Aide-mémoire des pilotes et SDK Windows en Markdown]({BASE}fr/installeur-et-sdk/quick-reference.md)',
    f'- [Compare editions]({BASE}guides/windows-input-release-compare/)',
    f'- [Comparer les pilotes Windows]({BASE}fr/pilotes-entree-windows/)',
    f'- [First Windows app runs without a driver]({BASE}guides/first-run/)',
    f'- [Essayer un outil sans ajouter de pilote]({BASE}fr/essayer-sans-pilote/)',
    '', '## Products', '',
]
reference_links.extend(f'- [{e["name"]}]({e["overview_url"]}): {e["use"]}' for e in editions.values())
reference_links.extend(['', '## First run', ''])
for e in editions.values():
    guides=e['first_run_guides']
    reference_links.extend([
        f'- [{e["name"]} first run in English]({guides["en"]})',
        f'- [Premier essai en français · {e["name"]}]({guides["fr"]})',
    ])
reference_links.extend(['', '## Signed demos', ''])
for e in editions.values():
    reference_links.extend([
        f'- [{e["name"]} {e["demo"]} demo download]({e["demo_download_url"]})',
        f'- [{e["name"]} demo release notes]({e["demo_url"]})',
    ])
reference_links.extend([
    '', '## SDK installation', '',
    f'- [Installer, driver and SDK]({BASE}guides/installer-and-sdk/)',
    f'- [Installateur, pilote et SDK]({BASE}fr/installeur-et-sdk/)',
    f'- [Verified registry SDK packages]({BASE}guides/windows-input-sdk-packages/)',
    f'- [Installation des SDK Windows en français]({BASE}fr/installer-sdk-windows/)',
    f'- [Java, PHP and Ruby SDK packages]({BASE}guides/windows-input-sdk-java-php-ruby/)',
    f'- [Paquets Java, PHP et Ruby]({BASE}fr/sdk-java-php-ruby/)',
    '', '## Support and licensing', '',
    f'- [Release without the one-hour demo limit]({BASE}about/evidence/#release-contact): Add titancsa on Discord and send the edition name. TitanCSA shares purchase details privately.',
    f'- [Version sans la limite d’une heure]({BASE}fr/pilotes-entree-windows/#contact-release): Contacte titancsa sur Discord et indique l’édition. Le lien d’achat est communiqué en privé.',
    f'- [Installation and activation help]({BASE}guides/release-activation-help/)',
    f'- [Dépannage de l’activation en français]({BASE}fr/activation-release/)',
    f'- [Prepare a report with the driver version, SDK version and error]({BASE}guides/release-activation-help/#support-report)',
    f'- [Préparer un rapport avec les versions du pilote et du SDK]({BASE}fr/activation-release/#rapport-support)',
    f'- [Vdevice Release Windows error 2]({BASE}guides/release-activation-help/#vdevice-error-2)',
    f'- [Vdevice Release erreur Windows 2]({BASE}fr/activation-release/#vdevice-erreur-2)',
    f'- [Cancel a monthly licence]({BASE}guides/release-activation-help/#cancel-subscription)',
    f'- [Résilier un abonnement mensuel]({BASE}fr/activation-release/#resilier-abonnement)',
    f'- [Evidence and support]({BASE}about/evidence/)',
    f'- [Vérifications et assistance TitanCSA]({BASE}fr/aide-et-verifications/)',
    '', '## Optional', '',
    f'- [Check a demo download’s SHA-256 or inspect a signed driver catalog]({BASE}guides/verify-windows-driver-package/)',
    f'- [Vérifier l’empreinte SHA-256 d’une démo ou la signature d’un pilote]({BASE}fr/verifier-pilote-windows/)',
    f'- [Authenticode results for the exact demo installer executables]({BASE}assets/demo-installer-authenticode-2026-11-27.json)',
    f'- [Vdevice signed Demo and Release validation]({BASE}assets/vdevice-signed-versions-2026-11-25.json)',
    f'- [Four Company installation and removal tests on Windows 11]({BASE}assets/company-driver-package-checks-2026-11-26.json)',
    f'- [Windows mouse driver switching test with two synthetic USB HID devices]({BASE}assets/interceptor-mouse-driver-switch-2026-11-26.json)',
    f'- [Windows SDK capture test with two virtual USB keyboards]({BASE}assets/interceptor-keyboard-mouse-two-keyboard-check-2026-11-26.json)',
    f'- [Browser Control first checks with Python 3.10 and 3.14]({BASE}assets/browser-python-first-run-2026-11-27.json)',
    f'- [Interceptor PyPI and four PowerShell Gallery status checks across setup and removal]({BASE}assets/sdk-registry-runtime-2026-11-27.json)',
    f'- [Vdevice Python wheel from GitHub and its driver status test]({BASE}guides/vdevice-virtual-usb-mouse/#python-sdk)',
    f'- [Paquet Python Vdevice et vérification du pilote]({BASE}fr/souris-usb-virtuelle-vdevice/#python-sdk)',
    f'- [Interception V2 Python wheel and device inventory]({BASE}guides/interception-v2-migration/#python-sdk)',
    f'- [Paquet Python Interception V2 et inventaire des périphériques]({BASE}fr/migrer-interception-v2/#python-sdk)',
    f'- [Interceptor Keyboard & Mouse driver status with Python]({BASE}guides/keyboard-mouse-first-run/#python-sdk)',
    f'- [Vérifier le pilote Keyboard & Mouse avec Python]({BASE}fr/tester-deux-claviers-windows/#python-sdk)',
    f'- [Interceptor Gamepad & Controller driver status with Python]({BASE}guides/gamepad-controller-first-run/#python-sdk)',
    f'- [Vérifier le pilote Gamepad & Controller avec Python]({BASE}fr/remapper-manette-windows/#python-sdk)',
    f'- [Titan Audio Link Python wheel and virtual audio inventory]({BASE}guides/titan-audio-link-first-run/#python-sdk)',
    f'- [Titan Audio Link demo r2 archive and byte-identical SDK and driver evidence]({BASE}assets/titan-audio-link-demo-archive-revision-2026-11-27.json)',
    f'- [Vdevice Demo five-minute countdown and restart check]({BASE}assets/vdevice-demo-countdown-2026-11-27.json)',
    f'- [Titan Audio Link capture at 57 minutes 30 seconds on the same Windows boot]({BASE}assets/titan-audio-link-extended-session-2026-11-27.json)',
    f'- [Paquet Python Titan Audio Link et vérification de la paire audio]({BASE}fr/micro-virtuel-titan-audio-link/#python-sdk)',
    f'- [Route Windows app audio into OBS with Titan Audio Link]({BASE}guides/titan-audio-link-obs/)',
    f'- [Envoyer le son d’une application Windows dans OBS]({BASE}fr/audio-application-obs/)',
    f'- [Standalone Rust ZIP quickstarts]({BASE}{rust_proof_path})',
    f'- [Rust crate checks with exact package hashes]({BASE}assets/rust-sdk-first-checks-2026-11-26.json)',
    f'- [Go module checks with exact package hashes]({BASE}assets/go-sdk-first-checks-2026-11-26.json)',
    f'- [npm and RubyGems package runtime checks]({BASE}assets/sdk-registry-runtime-2026-11-26.json)',
    f'- [Reproduce the Vdevice custom HID test]({BASE}guides/vdevice-custom-hid-test/)',
    f'- [Per-device AutoHotkey tutorial]({BASE}guides/autohotkey-remap-second-keyboard/)',
    f'- [Choose Raw Input or Interceptor READ for two keyboards]({BASE}guides/windows-raw-input-or-read/)',
    f'- [Choisir Raw Input ou Interceptor READ pour deux claviers]({BASE}fr/raw-input-ou-interceptor-read/)',
    f'- [Interceptor READ demo 1.0.11.27 startup validation]({BASE}assets/interceptor-read-startup-validation-2026-12-04.json)',
    f'- [Deuxième clavier avec AutoHotkey v2]({BASE}fr/remapper-deuxieme-clavier-autohotkey/)',
    f'- [Benchmark results and scope]({BASE}TitanCSA-Benchmarks/)',
    f'- [Guide updates RSS feed]({BASE}rss.xml)',
    f'- [Flux RSS des guides français]({BASE}fr/rss.xml)',
])
if audio_verified:
    reference_links.append(f'- [Titan Audio Link verification with Windows Memory Integrity]({audio_verified})')
for product in integration['products']:
    if report := product['demo'].get('trial_window_verification_url'):
        reference_links.append(f'- [{product["name"]} timed demo test]({report})')
(OUT/'llms.txt').write_text('\n'.join(reference_links)+'\n',encoding='utf8')
for language, guide in integration['guides'].items():
    write_sdk_reference(OUT/guide.removeprefix(BASE)/'quick-reference.md', BASE, integration, language)
write_starter(OUT,integration)
public_projects={**data,'source_fr':french_copy['source'],'projects':[]}
for project in projects:
    purpose, first_step=french_copy['projects'][project['name']]
    public_projects['projects'].append({**project,'plain_purpose_fr':purpose,'plain_first_step_fr':first_step})
(OUT/'projects.json').write_text(json.dumps(public_projects,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
if indexnow_key:(OUT/f'{indexnow_key}.txt').write_text(indexnow_key+'\n',encoding='utf8')
print('Built',len(pages),'public pages and',len(projects),'curated project entries')
