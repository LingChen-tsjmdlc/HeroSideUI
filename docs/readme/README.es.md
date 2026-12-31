# <picture><source type="image/svg+xml" srcset="assets/herosideui.svg">![HeroSideUI][cover]</picture>

<!-- markdownlint-configure-file
{ "MD033": { "allowed_elements": ["p","strong","img","br","sub","a",
  "picture","source","details","summary"] } }
-->

<p align="center">
  <strong>HeroSideUI</strong> ofrece 61 familias de componentes para
  aplicaciones de escritorio en Python con PySide6.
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
    <strong>Español</strong> ·
    <a href="README.fr.md">Français</a> ·
    <a href="README.de.md">Deutsch</a> ·
    <a href="README.ru.md">Русский</a> ·
    <a href="README.pt-BR.md">Português (BR)</a>
  </sub>
</p>

## ¿Por qué elegir HeroSideUI?

HeroSideUI lleva el diseño de HeroUI v2 a Qt Widgets. Puedes cambiar un solo
botón en una aplicación PySide6 existente o mantener el mismo diseño desde la
pantalla de inicio hasta la bandeja del sistema.

- **Integración gradual** — Los componentes de HeroSideUI y los widgets de Qt
  comparten el mismo diseño y conservan las señales, los slots y el bucle de
  eventos de tu aplicación.
- **Composición flexible** — Coloca tu buscador en la barra de título con
  `Window.set_center()`. Las tarjetas y los controles multimedia también
  aceptan tus propios `QWidget`.
- **Diseño coherente** — Define colores, fuentes y radios una sola vez. El tema
  puede seguir al sistema. Las etiquetas flotantes, las marcas de selección y
  las pestañas ya incluyen animaciones.
- **Interacciones de escritorio** — Un mismo `ContextMenu` se abre con el botón
  derecho o como barra flotante sin perder la selección de texto.
- **Control de la selección** — `Select` y `Tree` pueden gestionar la
  selección o dejar que la controle tu aplicación.
- **Multimedia opcional** — La base usa PySide6 Essentials. La opción `media`
  añade Qt Multimedia para reproducir audio y vídeo.

## Inicio rápido

1. **Instala HeroSideUI con Git**

   ```bash
   pip install git+https://github.com/LingChen-tsjmdlc/HeroSideUI.git@main
   ```

2. **Crea `main.py`**

   ```python
   from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
   from hero_side_ui import Button, HeroSideUIProvider, ThemeProvider

   app = QApplication([])
   HeroSideUIProvider.setup(app, theme="auto")

   window = QWidget()
   layout = QVBoxLayout(window)
   button = Button("Cambiar tema", color="default")
   button.clicked.connect(ThemeProvider.instance().toggle)
   layout.addWidget(button)
   window.show()
   app.exec()
   ```

3. **Ejecuta `python main.py`.**
   Pulsa **Cambiar tema** para alternar entre el modo claro y el oscuro.

## Directorio de componentes

- **Ventanas y escritorio**　[`Window`][Window] ·
  [`SplashScreen`][SplashScreen] · [`MenuBar`][MenuBar] ·
  [`SystemTray`][SystemTray] · [`ShortcutEditor`][ShortcutEditor] ·
  [`Kbd`][Kbd] · [`ThemeSwitcher`][ThemeSwitcher]
- **Navegación y menús**　[`Breadcrumbs`][Breadcrumbs] · [`Link`][Link] ·
  [`Tabs`][Tabs] · [`Dropdown`][Dropdown] · [`ContextMenu`][ContextMenu] ·
  [`Pagination`][Pagination]
- **Distribución**　[`Card`][Card] · [`Accordion`][Accordion] ·
  [`SplitView`][SplitView] · [`FlowLayout`][FlowLayout] ·
  [`ScrollShadow`][ScrollShadow] · [`Divider`][Divider] · [`Spacer`][Spacer]
- **Formularios y selección**　[`Button`][Button] ·
  [`ButtonGroup`][ButtonGroup] · [`Input`][Input] ·
  [`NumberInput`][NumberInput] · [`InputOtp`][InputOtp] ·
  [`Textarea`][Textarea] · [`Select`][Select] ·
  [`Autocomplete`][Autocomplete] · [`Listbox`][Listbox] ·
  [`Checkbox`][Checkbox] · [`CheckboxGroup`][CheckboxGroup] ·
  [`Radio`][Radio] · [`RadioGroup`][RadioGroup] · [`Switch`][Switch] ·
  [`Slider`][Slider]
- **Fecha y hora**　[`Calendar`][Calendar] · [`RangeCalendar`][RangeCalendar] ·
  [`DatePicker`][DatePicker] · [`DateRangePicker`][DateRangePicker] ·
  [`DateInput`][DateInput] · [`TimeInput`][TimeInput]
- **Datos y contenido**　[`Table`][Table] · [`Tree`][Tree] · [`Text`][Text] ·
  [`Avatar`][Avatar] · [`AvatarGroup`][AvatarGroup] · [`Badge`][Badge] ·
  [`Chip`][Chip] · [`Icon`][Icon] · [`Markdown`][Markdown] ·
  [`CodeBlock`][CodeBlock] · [`CodeEditor`][CodeEditor]
- **Color y multimedia**　[`ColorPalette`][ColorPalette] ·
  [`ColorPicker`][ColorPicker] · [`ScreenColorPicker`][ScreenColorPicker] ·
  [`Image`][Image] · [`Carousel`][Carousel] · [`AudioPlayer`][AudioPlayer] ·
  [`VideoPlayer`][VideoPlayer]
- **Elementos superpuestos**　[`Dialog`][Dialog] · [`Drawer`][Drawer] ·
  [`Popover`][Popover] · [`Tooltip`][Tooltip]
- **Avisos y estados**　[`Alert`][Alert] · [`Progress`][Progress] ·
  [`CircularProgress`][CircularProgress] · [`Spinner`][Spinner] ·
  [`Skeleton`][Skeleton] · [`Toast`][Toast]

## De los componentes a una aplicación de escritorio

### Demostración · Gestión de tareas

Esta aplicación de PySide6 utiliza componentes de HeroSideUI tanto en la
pantalla de inicio como en la ventana principal. El buscador de la barra de
título, la tabla de tareas, el formulario de edición y los cuadros de diálogo
comparten el mismo tema y cambian a la vez entre los modos claro y oscuro.

<picture>
  <source media="(prefers-color-scheme: dark)"
    srcset="assets/workspace-dark.webp">
  <img
    src="assets/workspace-light.webp"
    alt="Gestor de tareas en modo claro y oscuro con una lista de tareas, un
      panel de detalles y un cuadro de diálogo para crear tareas">
</picture>

## Documentación y contribuciones

Las guías de los componentes describen los valores predeterminados, las
señales y las interacciones con el teclado. La
[personalización del tema][custom] abarca los ajustes globales de la
aplicación. La guía de los [modos claro y oscuro][modes] explica cómo integrar
widgets personalizados. Las guías están en chino simplificado.

Las mejoras de la documentación y las pequeñas correcciones son bienvenidas
mediante pull requests. Las propuestas de nuevos componentes y cambios en la
API pública se debaten primero en [Issues][issues]. La
[guía de contribución][contribute] recoge las pautas para enviar cambios.

## Agradecimientos especiales

- [HeroUI][thanks-heroui] — El sistema de diseño de HeroUI v2 inspiró los
  colores, las formas y las interacciones de HeroSideUI.
- [Qt / PySide6][thanks-qt] — Qt Widgets y los enlaces para Python son la base
  de nuestros componentes de escritorio.
- [pyside-iconify][thanks-icons] — Permite cargar iconos de Iconify por nombre
  en Qt y guardarlos en la caché local.

Gracias a quienes prueban HeroSideUI, informan de problemas o contribuyen al
código y a la documentación.

## Licencia

HeroSideUI es un proyecto independiente de código abierto distribuido bajo la
[licencia MIT][license].
Este proyecto no está afiliado al proyecto HeroUI.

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
