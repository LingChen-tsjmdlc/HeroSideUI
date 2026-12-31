# <picture><source type="image/svg+xml" srcset="docs/readme/assets/herosideui.svg">![HeroSideUI][cover]</picture>

<!-- markdownlint-configure-file
{ "MD033": { "allowed_elements": ["p","strong","img","br","sub","a",
  "picture","source","details","summary"] } }
-->

<p align="center">
  <strong>HeroSideUI</strong> is a PySide6 library with 61 component families
  for Python desktop apps.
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
    <strong>English</strong> ·
    <a href="https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/readme/README.zh-CN.md">
      简体中文</a> ·
    <a href="https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/readme/README.ja.md">
      日本語</a> ·
    <a href="https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/readme/README.ko.md">
      한국어</a> ·
    <a href="https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/readme/README.es.md">
      Español</a> ·
    <a href="https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/readme/README.fr.md">
      Français</a> ·
    <a href="https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/readme/README.de.md">
      Deutsch</a> ·
    <a href="https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/readme/README.ru.md">
      Русский</a> ·
    <a href="https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/readme/README.pt-BR.md">
      Português (BR)</a>
  </sub>
</p>

## Why HeroSideUI?

HeroSideUI brings the visual language of HeroUI v2 to Qt Widgets. Replace a
single button in an existing PySide6 app, or carry the same design from the
splash screen to the system tray.

- **Gradual adoption** — Mix HeroSideUI and standard Qt widgets in the same
  layout. Keep your existing signals, slots and event loop.
- **Composable widgets** — Put an existing search box in the title bar with
  `Window.set_center()`. Cards and media controls also accept your own
  `QWidget` instances.
- **Consistent design** — Set colors, fonts and radii once. Follow the system
  theme and get built-in motion for floating labels, checkmarks and tabs.
- **Desktop interactions** — The same `ContextMenu` can open on right-click or
  appear as a floating toolbar while keeping the text selected.
- **Selection control** — `Select` and `Tree` can track selection themselves
  or let your app control it.
- **Optional media** — The core uses PySide6 Essentials. Add the `media` extra
  for audio and video playback with Qt Multimedia.

## Quick start

1. **Install HeroSideUI with Git**

   ```bash
   pip install git+https://github.com/LingChen-tsjmdlc/HeroSideUI.git@main
   ```

2. **Create `main.py`**

   ```python
   from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
   from hero_side_ui import Button, HeroSideUIProvider, ThemeProvider

   app = QApplication([])
   HeroSideUIProvider.setup(app, theme="auto")

   window = QWidget()
   layout = QVBoxLayout(window)
   button = Button("Switch theme", color="default")
   button.clicked.connect(ThemeProvider.instance().toggle)
   layout.addWidget(button)
   window.show()
   app.exec()
   ```

3. **Run `python main.py`.**
   Click **Switch theme** to toggle between light and dark mode.

## Component directory

- **Windows and desktop**　[`Window`][Window] · [`SplashScreen`][SplashScreen] ·
  [`MenuBar`][MenuBar] · [`SystemTray`][SystemTray] ·
  [`ShortcutEditor`][ShortcutEditor] · [`Kbd`][Kbd] ·
  [`ThemeSwitcher`][ThemeSwitcher]
- **Navigation and menus**　[`Breadcrumbs`][Breadcrumbs] · [`Link`][Link] ·
  [`Tabs`][Tabs] · [`Dropdown`][Dropdown] · [`ContextMenu`][ContextMenu] ·
  [`Pagination`][Pagination]
- **Layout**　[`Card`][Card] · [`Accordion`][Accordion] ·
  [`SplitView`][SplitView] · [`FlowLayout`][FlowLayout] ·
  [`ScrollShadow`][ScrollShadow] · [`Divider`][Divider] · [`Spacer`][Spacer]
- **Forms and selection**　[`Button`][Button] · [`ButtonGroup`][ButtonGroup] ·
  [`Input`][Input] · [`NumberInput`][NumberInput] · [`InputOtp`][InputOtp] ·
  [`Textarea`][Textarea] · [`Select`][Select] ·
  [`Autocomplete`][Autocomplete] · [`Listbox`][Listbox] ·
  [`Checkbox`][Checkbox] · [`CheckboxGroup`][CheckboxGroup] ·
  [`Radio`][Radio] · [`RadioGroup`][RadioGroup] · [`Switch`][Switch] ·
  [`Slider`][Slider]
- **Date and time**　[`Calendar`][Calendar] · [`RangeCalendar`][RangeCalendar] ·
  [`DatePicker`][DatePicker] · [`DateRangePicker`][DateRangePicker] ·
  [`DateInput`][DateInput] · [`TimeInput`][TimeInput]
- **Data and content**　[`Table`][Table] · [`Tree`][Tree] · [`Text`][Text] ·
  [`Avatar`][Avatar] · [`AvatarGroup`][AvatarGroup] · [`Badge`][Badge] ·
  [`Chip`][Chip] · [`Icon`][Icon] · [`Markdown`][Markdown] ·
  [`CodeBlock`][CodeBlock] · [`CodeEditor`][CodeEditor]
- **Color and media**　[`ColorPalette`][ColorPalette] ·
  [`ColorPicker`][ColorPicker] · [`ScreenColorPicker`][ScreenColorPicker] ·
  [`Image`][Image] · [`Carousel`][Carousel] · [`AudioPlayer`][AudioPlayer] ·
  [`VideoPlayer`][VideoPlayer]
- **Overlays**　[`Dialog`][Dialog] · [`Drawer`][Drawer] · [`Popover`][Popover] ·
  [`Tooltip`][Tooltip]
- **Feedback**　[`Alert`][Alert] · [`Progress`][Progress] ·
  [`CircularProgress`][CircularProgress] · [`Spinner`][Spinner] ·
  [`Skeleton`][Skeleton] · [`Toast`][Toast]

## From components to a desktop app

### App demo · Task management

This PySide6 app uses HeroSideUI components for both the splash screen and the
main window. The search field in the title bar, the task table, the edit form,
and the dialogs share one theme and switch between light and dark modes
together.

<picture>
  <source media="(prefers-color-scheme: dark)"
    srcset="docs/readme/assets/workspace-dark.webp">
  <img
    src="docs/readme/assets/workspace-light.webp"
    alt="Task manager switching between light and dark modes, with a task
      list, a details pane, and a dialog for creating tasks">
</picture>

## Documentation and contributions

The component guides document default values, signals and keyboard controls.
[Theme customization][custom] describes app-wide settings. The guide to
[light and dark modes][modes] shows how custom widgets can follow theme
changes. The guides are in Simplified Chinese.

We welcome pull requests for documentation edits and small fixes. Discussions
about new components and public API changes start in [Issues][issues]. The
[contributing guide][contribute] explains how to submit a change.

## Special thanks

- [HeroUI][thanks-heroui] — The v2 design system inspired HeroSideUI’s colors,
  shapes and interaction patterns.
- [Qt / PySide6][thanks-qt] — Qt Widgets and the Python bindings provide the
  foundation for our desktop components.
- [pyside-iconify][thanks-icons] — Brings Iconify icons to Qt with on-demand
  loading and local caching.

Thank you to everyone who tests HeroSideUI, reports issues, or contributes
code and documentation.

## License

HeroSideUI is an independent open source project released under the
[MIT license][license].
This project is not affiliated with the HeroUI project.

[cover]: docs/readme/assets/herosideui.webp
[Window]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/window.md
[SplashScreen]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/splash_screen.md
[MenuBar]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/menu_bar.md
[SystemTray]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/system_tray.md
[ShortcutEditor]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/shortcut_editor.md
[Kbd]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/kbd.md
[ThemeSwitcher]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/theme_switcher.md
[Breadcrumbs]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/breadcrumbs.md
[Link]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/link.md
[Tabs]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/tabs.md
[Dropdown]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/dropdown.md
[ContextMenu]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/context_menu.md
[Pagination]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/pagination.md
[Card]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/card.md
[Accordion]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/accordion.md
[SplitView]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/split_view.md
[FlowLayout]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/flow_layout.md
[ScrollShadow]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/scroll_shadow.md
[Divider]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/divider.md
[Spacer]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/spacer.md
[Button]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/button.md
[ButtonGroup]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/button.md
[Input]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/input.md
[NumberInput]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/number_input.md
[InputOtp]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/input_otp.md
[Textarea]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/textarea.md
[Select]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/select.md
[Autocomplete]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/autocomplete.md
[Listbox]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/listbox.md
[Checkbox]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/checkbox.md
[CheckboxGroup]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/checkbox.md
[Radio]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/radio.md
[RadioGroup]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/radio.md
[Switch]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/switch.md
[Slider]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/slider.md
[Calendar]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/calendar.md
[RangeCalendar]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/calendar.md
[DatePicker]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/date_picker.md
[DateRangePicker]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/date_picker.md
[DateInput]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/date_input.md
[TimeInput]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/time_input.md
[Table]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/table.md
[Tree]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/tree.md
[Text]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/text.md
[Avatar]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/avatar.md
[AvatarGroup]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/avatar.md
[Badge]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/badge.md
[Chip]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/chip.md
[Icon]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/icon.md
[Markdown]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/markdown.md
[CodeBlock]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/code_block.md
[CodeEditor]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/code_editor.md
[ColorPalette]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/color_palette.md
[ColorPicker]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/color_picker.md
[ScreenColorPicker]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/screen_color_picker.md
[Image]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/image.md
[Carousel]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/carousel.md
[AudioPlayer]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/media_player.md
[VideoPlayer]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/media_player.md
[Dialog]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/dialog.md
[Drawer]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/drawer.md
[Popover]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/popover.md
[Tooltip]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/tooltip.md
[Alert]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/alert.md
[Progress]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/progress.md
[CircularProgress]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/progress.md
[Spinner]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/spinner.md
[Skeleton]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/skeleton.md
[Toast]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/components/toast.md
[custom]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/theme/theme-customization.md
[modes]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/docs/theme/theme-provider.md
[issues]: https://github.com/LingChen-tsjmdlc/HeroSideUI/issues
[contribute]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/CONTRIBUTING.md
[license]: https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/LICENSE
[thanks-heroui]: https://heroui.com/
[thanks-qt]: https://doc.qt.io/qtforpython-6/
[thanks-icons]: https://github.com/LingChen-tsjmdlc/pyside-iconify
