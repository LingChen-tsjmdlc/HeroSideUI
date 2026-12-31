# <picture><source type="image/svg+xml" srcset="assets/herosideui.svg">![HeroSideUI][cover]</picture>

<!-- markdownlint-configure-file
{ "MD033": { "allowed_elements": ["p","strong","img","br","sub","a",
  "picture","source","details","summary"] } }
-->

<p align="center">
  <strong>HeroSideUI</strong> объединяет 61 семейство компонентов для
  настольных приложений на Python с PySide6.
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
    <a href="README.de.md">Deutsch</a> ·
    <strong>Русский</strong> ·
    <a href="README.pt-BR.md">Português (BR)</a>
  </sub>
</p>

## Зачем выбирать HeroSideUI?

HeroSideUI переносит визуальный стиль HeroUI v2 в Qt Widgets. Замените одну
кнопку в готовом приложении PySide6 или оформите в едином стиле всё приложение
от заставки до системного трея.

- **Постепенное внедрение** — Компоненты HeroSideUI и стандартные виджеты Qt
  можно размещать в одном макете, сохраняя сигналы, слоты и цикл событий
  приложения.
- **Гибкая компоновка** — Поместите своё поле поиска в заголовок окна с помощью
  `Window.set_center()`. Карточки и элементы управления плеером также принимают
  ваши `QWidget`.
- **Единый дизайн** — Задайте цвета, шрифты и радиусы скругления один раз. Тема
  может следовать системной. Плавающие подписи, флажки и вкладки уже
  поддерживают анимацию.
- **Настольные приложения** — Один и тот же `ContextMenu` открывается по правой
  кнопке мыши или как панель инструментов с сохранением выделенного текста.
- **Управление выбором** — `Select` и `Tree` могут управлять выбором
  самостоятельно или передать управление приложению.
- **Мультимедиа по выбору** — Для базовой установки достаточно PySide6
  Essentials. Опция `media` добавляет Qt Multimedia для воспроизведения аудио и
  видео.

## Быстрый старт

1. **Установите HeroSideUI с помощью Git**

   ```bash
   pip install git+https://github.com/LingChen-tsjmdlc/HeroSideUI.git@main
   ```

2. **Создайте файл `main.py`**

   ```python
   from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
   from hero_side_ui import Button, HeroSideUIProvider, ThemeProvider

   app = QApplication([])
   HeroSideUIProvider.setup(app, theme="auto")

   window = QWidget()
   layout = QVBoxLayout(window)
   button = Button("Сменить тему", color="default")
   button.clicked.connect(ThemeProvider.instance().toggle)
   layout.addWidget(button)
   window.show()
   app.exec()
   ```

3. **Выполните `python main.py`.**
   Нажмите «Сменить тему», чтобы переключиться между светлой и тёмной темами.

## Каталог компонентов

- **Окна и рабочий стол**　[`Window`][Window] · [`SplashScreen`][SplashScreen] ·
  [`MenuBar`][MenuBar] · [`SystemTray`][SystemTray] ·
  [`ShortcutEditor`][ShortcutEditor] · [`Kbd`][Kbd] ·
  [`ThemeSwitcher`][ThemeSwitcher]
- **Навигация и меню**　[`Breadcrumbs`][Breadcrumbs] · [`Link`][Link] ·
  [`Tabs`][Tabs] · [`Dropdown`][Dropdown] · [`ContextMenu`][ContextMenu] ·
  [`Pagination`][Pagination]
- **Компоновка**　[`Card`][Card] · [`Accordion`][Accordion] ·
  [`SplitView`][SplitView] · [`FlowLayout`][FlowLayout] ·
  [`ScrollShadow`][ScrollShadow] · [`Divider`][Divider] · [`Spacer`][Spacer]
- **Формы и выбор значений**　[`Button`][Button] ·
  [`ButtonGroup`][ButtonGroup] · [`Input`][Input] ·
  [`NumberInput`][NumberInput] · [`InputOtp`][InputOtp] ·
  [`Textarea`][Textarea] · [`Select`][Select] ·
  [`Autocomplete`][Autocomplete] · [`Listbox`][Listbox] ·
  [`Checkbox`][Checkbox] · [`CheckboxGroup`][CheckboxGroup] ·
  [`Radio`][Radio] · [`RadioGroup`][RadioGroup] · [`Switch`][Switch] ·
  [`Slider`][Slider]
- **Дата и время**　[`Calendar`][Calendar] · [`RangeCalendar`][RangeCalendar] ·
  [`DatePicker`][DatePicker] · [`DateRangePicker`][DateRangePicker] ·
  [`DateInput`][DateInput] · [`TimeInput`][TimeInput]
- **Данные и содержимое**　[`Table`][Table] · [`Tree`][Tree] · [`Text`][Text] ·
  [`Avatar`][Avatar] · [`AvatarGroup`][AvatarGroup] · [`Badge`][Badge] ·
  [`Chip`][Chip] · [`Icon`][Icon] · [`Markdown`][Markdown] ·
  [`CodeBlock`][CodeBlock] · [`CodeEditor`][CodeEditor]
- **Цвета и мультимедиа**　[`ColorPalette`][ColorPalette] ·
  [`ColorPicker`][ColorPicker] · [`ScreenColorPicker`][ScreenColorPicker] ·
  [`Image`][Image] · [`Carousel`][Carousel] · [`AudioPlayer`][AudioPlayer] ·
  [`VideoPlayer`][VideoPlayer]
- **Всплывающие элементы**　[`Dialog`][Dialog] · [`Drawer`][Drawer] ·
  [`Popover`][Popover] · [`Tooltip`][Tooltip]
- **Обратная связь**　[`Alert`][Alert] · [`Progress`][Progress] ·
  [`CircularProgress`][CircularProgress] · [`Spinner`][Spinner] ·
  [`Skeleton`][Skeleton] · [`Toast`][Toast]

## От компонентов к настольному приложению

### Демонстрация · Управление задачами

В этом приложении на PySide6 и заставка, и главное окно собраны из компонентов
HeroSideUI. Поле поиска в заголовке окна, таблица задач, форма редактирования
и диалоговые окна используют общую тему и одновременно переключаются между
светлым и тёмным режимами.

<picture>
  <source media="(prefers-color-scheme: dark)"
    srcset="assets/workspace-dark.webp">
  <img
    src="assets/workspace-light.webp"
    alt="Менеджер задач в светлой и тёмной темах со списком задач, панелью
      сведений и диалогом создания задачи">
</picture>

## Документация и участие в проекте

В руководствах по компонентам описаны значения по умолчанию, сигналы и
управление с клавиатуры. [Настройка темы][custom] охватывает параметры всего
приложения, а раздел [«Светлая и тёмная темы»][modes] объясняет, как
подключить собственные виджеты. Руководства написаны на упрощённом китайском
языке.

Мы приветствуем пул-реквесты с правками документации и небольшими
исправлениями. Новые компоненты и изменения публичного API сначала обсуждаем в
[Issues][issues]. Порядок подачи изменений описан в
[руководстве для участников][contribute].

## Особая благодарность

- [HeroUI][thanks-heroui] — Дизайн-система HeroUI v2 вдохновила нас при выборе
  цветов, форм и способов взаимодействия в HeroSideUI.
- [Qt / PySide6][thanks-qt] — Qt Widgets и привязки для Python лежат в основе
  наших компонентов для настольных приложений.
- [pyside-iconify][thanks-icons] — Позволяет загружать значки Iconify по имени
  в Qt и сохранять их в локальном кеше.

Спасибо всем, кто тестирует HeroSideUI, сообщает о проблемах, улучшает
документацию и пишет код.

## Лицензия

HeroSideUI — независимый проект с открытым исходным кодом под
[лицензией MIT][license].
Этот проект не связан с проектом HeroUI.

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
