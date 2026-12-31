# <picture><source type="image/svg+xml" srcset="assets/herosideui.svg">![HeroSideUI][cover]</picture>

<!-- markdownlint-configure-file
{ "MD033": { "allowed_elements": ["p","strong","img","br","sub","a",
  "picture","source","details","summary"] } }
-->

<p align="center">
  <strong>HeroSideUI</strong> bietet 61 Komponentenfamilien für
  Python-Desktopanwendungen mit PySide6.
</p>

<p align="center">
  <a
    href="https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/pyproject.toml"><img
    alt="HeroSideUI · main"
    src="https://img.shields.io/badge/dynamic/toml?url=https%3A%2F%2Fraw.githubusercontent.com%2FLingChen-tsjmdlc%2FHeroSideUI%2Fmain%2Fpyproject.toml&amp;query=%24.project.version&amp;label=main&amp;color=0072F5&amp;logo=github&amp;logoColor=white"></a>
  <a
    href="https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/pyproject.toml"><img
    alt="Python 3.10–3.14"
    src="https://img.shields.io/badge/Python-3.10%E2%80%933.14-blue?style=flat&amp;color=0072F5&amp;logo=python&amp;logoColor=white"></a>
  <a
    href="https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/pyproject.toml"><img
    alt="PySide6 Essentials 6.11+"
    src="https://img.shields.io/badge/PySide6-6.11%2B-blue?style=flat&amp;color=0072F5&amp;logo=qt&amp;logoColor=white"></a>
  <a
    href="https://github.com/LingChen-tsjmdlc/HeroSideUI/actions/workflows/ci.yml"><img
    alt="CI"
    src="https://img.shields.io/github/actions/workflow/status/LingChen-tsjmdlc/HeroSideUI/ci.yml?branch=main&amp;label=CI&amp;logo=githubactions&amp;logoColor=white"></a>
  <a
    href="https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/LICENSE"><img
    alt="MIT"
    src="https://img.shields.io/github/license/LingChen-tsjmdlc/HeroSideUI?label=license&amp;color=0072F5&amp;logo=opensourceinitiative&amp;logoColor=white"></a>
  <br>
  <sub>
    <a href="../../README.md">English</a> ·
    <a href="README.zh-CN.md">简体中文</a> ·
    <a href="README.ja.md">日本語</a> ·
    <a href="README.ko.md">한국어</a> ·
    <a href="README.es.md">Español</a> ·
    <a href="README.fr.md">Français</a> ·
    <strong>Deutsch</strong> ·
    <a href="README.ru.md">Русский</a> ·
    <a href="README.pt-BR.md">Português (BR)</a>
  </sub>
</p>

## Warum HeroSideUI?

HeroSideUI bringt die Designsprache von HeroUI v2 in Qt Widgets. Ersetzen Sie
eine einzelne Schaltfläche in einer PySide6-Anwendung oder nutzen Sie dasselbe
Design vom Startbildschirm bis zum Infobereich.

- **Schrittweise Integration** — HeroSideUI und Qt-Widgets lassen sich im
  selben Layout kombinieren. Signale, Slots und Ereignisschleife bleiben
  erhalten.
- **Eigene Widgets** — Mit `Window.set_center()` setzen Sie Ihr Suchfeld in die
  Titelleiste. Karten und Mediensteuerung nehmen ebenfalls eigene
  `QWidget`-Instanzen auf.
- **Einheitliches Design** — Farben, Schriften und Radien zentral festlegen,
  dem Systemdesign folgen und integrierte Animationen für Feldbeschriftungen,
  Häkchen und Tabs nutzen.
- **Desktop-Interaktion** — Dasselbe `ContextMenu` öffnet sich per Rechtsklick
  oder als schwebende Werkzeugleiste, ohne die Textauswahl aufzuheben.
- **Auswahl** — `Select` und `Tree` können die Auswahl selbst verwalten oder
  der Anwendung überlassen.
- **Optionale Medienwiedergabe** — Die Basis nutzt PySide6 Essentials. Das
  Extra `media` ergänzt Qt Multimedia für Audio und Video.

## Schnellstart

1. **HeroSideUI mit Git installieren**

   ```bash
   pip install git+https://github.com/LingChen-tsjmdlc/HeroSideUI.git@main
   ```

2. **`main.py` erstellen**

   ```python
   from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
   from hero_side_ui import Button, HeroSideUIProvider, ThemeProvider

   app = QApplication([])
   HeroSideUIProvider.setup(app, theme="auto")

   window = QWidget()
   layout = QVBoxLayout(window)
   button = Button("Design wechseln", color="default")
   button.clicked.connect(ThemeProvider.instance().toggle)
   layout.addWidget(button)
   window.show()
   app.exec()
   ```

3. **`python main.py` ausführen.**
   Mit **Design wechseln** schalten Sie zwischen hellem und dunklem Modus um.

## Komponentenverzeichnis

- **Fenster und Desktop**　[`Window`][Window] · [`SplashScreen`][SplashScreen] ·
  [`MenuBar`][MenuBar] · [`SystemTray`][SystemTray] ·
  [`ShortcutEditor`][ShortcutEditor] · [`Kbd`][Kbd] ·
  [`ThemeSwitcher`][ThemeSwitcher]
- **Navigation und Menüs**　[`Breadcrumbs`][Breadcrumbs] · [`Link`][Link] ·
  [`Tabs`][Tabs] · [`Dropdown`][Dropdown] · [`ContextMenu`][ContextMenu] ·
  [`Pagination`][Pagination]
- **Layout**　[`Card`][Card] · [`Accordion`][Accordion] ·
  [`SplitView`][SplitView] · [`FlowLayout`][FlowLayout] ·
  [`ScrollShadow`][ScrollShadow] · [`Divider`][Divider] · [`Spacer`][Spacer]
- **Formulare und Auswahl**　[`Button`][Button] · [`ButtonGroup`][ButtonGroup] ·
  [`Input`][Input] · [`NumberInput`][NumberInput] · [`InputOtp`][InputOtp] ·
  [`Textarea`][Textarea] · [`Select`][Select] ·
  [`Autocomplete`][Autocomplete] · [`Listbox`][Listbox] ·
  [`Checkbox`][Checkbox] · [`CheckboxGroup`][CheckboxGroup] ·
  [`Radio`][Radio] · [`RadioGroup`][RadioGroup] · [`Switch`][Switch] ·
  [`Slider`][Slider]
- **Datum und Uhrzeit**　[`Calendar`][Calendar] ·
  [`RangeCalendar`][RangeCalendar] · [`DatePicker`][DatePicker] ·
  [`DateRangePicker`][DateRangePicker] · [`DateInput`][DateInput] ·
  [`TimeInput`][TimeInput]
- **Daten und Inhalte**　[`Table`][Table] · [`Tree`][Tree] · [`Text`][Text] ·
  [`Avatar`][Avatar] · [`AvatarGroup`][AvatarGroup] · [`Badge`][Badge] ·
  [`Chip`][Chip] · [`Icon`][Icon] · [`Markdown`][Markdown] ·
  [`CodeBlock`][CodeBlock] · [`CodeEditor`][CodeEditor]
- **Farben und Medien**　[`ColorPalette`][ColorPalette] ·
  [`ColorPicker`][ColorPicker] · [`ScreenColorPicker`][ScreenColorPicker] ·
  [`Image`][Image] · [`Carousel`][Carousel] · [`AudioPlayer`][AudioPlayer] ·
  [`VideoPlayer`][VideoPlayer]
- **Einblendungen**　[`Dialog`][Dialog] · [`Drawer`][Drawer] ·
  [`Popover`][Popover] · [`Tooltip`][Tooltip]
- **Rückmeldungen**　[`Alert`][Alert] · [`Progress`][Progress] ·
  [`CircularProgress`][CircularProgress] · [`Spinner`][Spinner] ·
  [`Skeleton`][Skeleton] · [`Toast`][Toast]

## Von einzelnen Komponenten zur Desktop-Anwendung

### App-Demo · Aufgabenverwaltung

Diese PySide6-Anwendung verwendet HeroSideUI-Komponenten für den
Startbildschirm und das Hauptfenster. Das Suchfeld in der Titelleiste, die
Aufgabentabelle, das Bearbeitungsformular und die Dialoge wechseln gemeinsam
zwischen hellem und dunklem Design.

<picture>
  <source media="(prefers-color-scheme: dark)"
    srcset="assets/workspace-dark.webp">
  <img
    src="assets/workspace-light.webp"
    alt="Aufgabenverwaltung im hellen und dunklen Design mit Aufgabenliste,
      Detailansicht und Dialog zum Erstellen einer Aufgabe">
</picture>

## Dokumentation und Mitarbeit

Die Komponentenhandbücher beschreiben Standardwerte, Signale und
Tastaturbedienung. Die [Designanpassung][custom] behandelt anwendungsweite
Einstellungen. [Heller und dunkler Modus][modes] erklärt die Einbindung
eigener Widgets. Die Handbücher sind auf vereinfachtem Chinesisch verfügbar.

Verbesserungen der Dokumentation und kleine Korrekturen sind als Pull Requests
willkommen. Neue Komponenten und Änderungen an der öffentlichen API werden
zunächst unter [Issues][issues] besprochen. Hinweise zum Einreichen von
Beiträgen finden sich im [Leitfaden für Mitwirkende][contribute].

## Besonderer Dank

- [HeroUI][thanks-heroui] — Das Designsystem von HeroUI v2 inspirierte die
  Farben, Formen und Interaktionen von HeroSideUI.
- [Qt / PySide6][thanks-qt] — Qt Widgets und die Python-Anbindungen bilden die
  Grundlage unserer Desktop-Komponenten.
- [pyside-iconify][thanks-icons] — Lädt Iconify-Symbole in Qt bei Bedarf und
  speichert sie lokal zwischen.

Vielen Dank an alle, die HeroSideUI testen, Fehler melden oder zum Code und
zur Dokumentation beitragen.

## Lizenz

HeroSideUI ist ein unabhängiges Open-Source-Projekt unter der
[MIT-Lizenz][license].
Dieses Projekt ist nicht mit dem HeroUI-Projekt verbunden.

[cover]: assets/herosideui.webp
[Window]: ../components/window.md
[SplashScreen]: ../components/splash_screen.md
[MenuBar]: ../components/menu_bar.md
[SystemTray]: ../components/system_tray.md
[ShortcutEditor]: ../components/shortcut_editor.md
[Kbd]: ../components/kbd.md
[ThemeSwitcher]: ../components/theme_switcher.md
[Breadcrumbs]: ../components/breadcrumbs.md
[Link]: ../components/link.md
[Tabs]: ../components/tabs.md
[Dropdown]: ../components/dropdown.md
[ContextMenu]: ../components/context_menu.md
[Pagination]: ../components/pagination.md
[Card]: ../components/card.md
[Accordion]: ../components/accordion.md
[SplitView]: ../components/split_view.md
[FlowLayout]: ../components/flow_layout.md
[ScrollShadow]: ../components/scroll_shadow.md
[Divider]: ../components/divider.md
[Spacer]: ../components/spacer.md
[Button]: ../components/button.md
[ButtonGroup]: ../components/button.md
[Input]: ../components/input.md
[NumberInput]: ../components/number_input.md
[InputOtp]: ../components/input_otp.md
[Textarea]: ../components/textarea.md
[Select]: ../components/select.md
[Autocomplete]: ../components/autocomplete.md
[Listbox]: ../components/listbox.md
[Checkbox]: ../components/checkbox.md
[CheckboxGroup]: ../components/checkbox.md
[Radio]: ../components/radio.md
[RadioGroup]: ../components/radio.md
[Switch]: ../components/switch.md
[Slider]: ../components/slider.md
[Calendar]: ../components/calendar.md
[RangeCalendar]: ../components/calendar.md
[DatePicker]: ../components/date_picker.md
[DateRangePicker]: ../components/date_picker.md
[DateInput]: ../components/date_input.md
[TimeInput]: ../components/time_input.md
[Table]: ../components/table.md
[Tree]: ../components/tree.md
[Text]: ../components/text.md
[Avatar]: ../components/avatar.md
[AvatarGroup]: ../components/avatar.md
[Badge]: ../components/badge.md
[Chip]: ../components/chip.md
[Icon]: ../components/icon.md
[Markdown]: ../components/markdown.md
[CodeBlock]: ../components/code_block.md
[CodeEditor]: ../components/code_editor.md
[ColorPalette]: ../components/color_palette.md
[ColorPicker]: ../components/color_picker.md
[ScreenColorPicker]: ../components/screen_color_picker.md
[Image]: ../components/image.md
[Carousel]: ../components/carousel.md
[AudioPlayer]: ../components/media_player.md
[VideoPlayer]: ../components/media_player.md
[Dialog]: ../components/dialog.md
[Drawer]: ../components/drawer.md
[Popover]: ../components/popover.md
[Tooltip]: ../components/tooltip.md
[Alert]: ../components/alert.md
[Progress]: ../components/progress.md
[CircularProgress]: ../components/progress.md
[Spinner]: ../components/spinner.md
[Skeleton]: ../components/skeleton.md
[Toast]: ../components/toast.md
[custom]: ../theme/theme-customization.md
[modes]: ../theme/theme-provider.md
[issues]: https://github.com/LingChen-tsjmdlc/HeroSideUI/issues
[contribute]: ../../CONTRIBUTING.md
[license]: ../../LICENSE
[thanks-heroui]: https://heroui.com/
[thanks-qt]: https://doc.qt.io/qtforpython-6/
[thanks-icons]: https://github.com/LingChen-tsjmdlc/pyside-iconify
