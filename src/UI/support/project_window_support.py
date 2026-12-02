# Copyright © 2026 OldNestling
# License: GPLv3 (GNU General Public License Version 3)

# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If not, see <https://www.gnu.org/licenses/>.

from pathlib import Path
from typing import TYPE_CHECKING
if TYPE_CHECKING:
	from ..project_window import MainProjectTab 

from PyQt6.QtWidgets import (
	QApplication, QWidget, QLabel, QPushButton, QDialog, 
	QDialogButtonBox, QVBoxLayout, QHBoxLayout, QLineEdit,
	QPlainTextEdit, QMessageBox, QTableWidget, QTableWidgetItem, 
	QHeaderView, QComboBox, QCompleter, QMenu, QStyledItemDelegate,
	QStyleOptionViewItem, QStyle, QDialog, QVBoxLayout, QGroupBox,
	QLabel, QFrame, QTextBrowser
	)
from PyQt6.QtCore import Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QColor, QPixmap, QDesktopServices

from Core.Project import File_BoQ
from Core.Utilities import text_after, text_before
from ..ui_utilities import MultilineTextDelegate, create_ok_cancel_buttons

from Templates.About import (
	ABOUT, COPYRIGHT, SUPPORT_PLEASE, PROGRAM_NAME, PROGRAM_VERSION, PARTICIPANTS,
	COMMUNICATION_AND_RECEIPTS, TUTORIAL, AUTHOR, GITHUB
)

from ..ui_utilities import create_separator
from ..resources.icons import Icons
from ..support.widgets import SegmentedProgressBar



class Project_Info_Edit_Dialog(QDialog):
	""" Окно редактирования данных проекта """
	def __init__(
		self,
		parent,
		chiefs,
		construction_site,
		shorted_name,
		code,
		verifier_name,
		description
	):
		super().__init__(parent)
		self.setWindowTitle('Редактирование информации о проекте')
		self.setModal(True)

		edit_layout = QVBoxLayout(self)

		self.construction_site_edit_line = QPlainTextEdit(construction_site)
		self.construction_site_edit_line.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
		self.construction_site_edit_line.setMaximumHeight(100)
		self.construction_site_edit_line.setMinimumWidth(600)
		edit_layout.addWidget(QLabel('Наименование объекта:'))
		edit_layout.addWidget(self.construction_site_edit_line)

		self.shorted_name_linde_edit = QLineEdit(shorted_name)
		self.shorted_name_linde_edit.setPlaceholderText('Отображается в названии окна')
		edit_layout.addWidget(QLabel('Короткое наименование:'))
		edit_layout.addWidget(self.shorted_name_linde_edit or '')

		self._code_edit_line = QLineEdit(code)
		edit_layout.addWidget(QLabel('Шифр: '))
		edit_layout.addWidget(self._code_edit_line)

		self._verifier_edit_combobox = QComboBox()
		verifiers_list = chiefs
		self._verifier_edit_combobox.addItems(verifiers_list)
		self._verifier_edit_combobox.setEditable(True)
		self._verifier_edit_combobox.setCurrentText(verifier_name)
		edit_layout.addWidget(QLabel('ГИП: '))
		edit_layout.addWidget(self._verifier_edit_combobox)
		
		self.description_edit_plain = QPlainTextEdit(description)
		self.description_edit_plain.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
		self.description_edit_plain.setMinimumWidth(600)
		edit_layout.addWidget(QLabel('Описание объекта:'))
		edit_layout.addWidget(self.description_edit_plain)

		project_info_edit_buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
		ok_button = project_info_edit_buttons.button(QDialogButtonBox.StandardButton.Ok)
		ok_button.setText('Применить')
		cancel_button = project_info_edit_buttons.button(QDialogButtonBox.StandardButton.Cancel)
		cancel_button.setText('Отменить')
		project_info_edit_buttons.accepted.connect(self.accept)
		project_info_edit_buttons.rejected.connect(self.reject)

		edit_layout.addWidget(project_info_edit_buttons)

	def get_data(self):
		shorted_name = self.shorted_name_linde_edit.text()
		output = {
			'ConstructionSite': self.construction_site_edit_line.toPlainText(),
			'Code': self._code_edit_line.text(),
			'ShortedName': shorted_name if shorted_name else None,
			'VerifierName': self._verifier_edit_combobox.currentText(),
			'Description': self.description_edit_plain.toPlainText()
		}
		return output



class ColorTextDelegate(QStyledItemDelegate):
	"""
	Красит текст ячейки в QColor, лежащий в Qt.ItemDataRole.UserRole.
	Игнорирует QSS-правила QTableWidget::item { color: ... }.
	Если в UserRole не QColor — работает как обычный делегат.
	"""
	def paint(self, painter, option, index):
		color = index.data(Qt.ItemDataRole.UserRole)
		if not isinstance(color, QColor):
			super().paint(painter, option, index)
			return
		
		opt = QStyleOptionViewItem(option)
		self.initStyleOption(opt, index)

		text = opt.text
		opt.text = ''	# Стиль не должен рисовать текст своим цветом
		
		widget = opt.widget
		style = widget.style() if widget else QApplication.style()
		style.drawControl(
			QStyle.ControlElement.CE_ItemViewItem, opt, painter, widget
		)

		painter.save()
		painter.setPen(color)
		painter.setFont(opt.font)
		text_rect = style.subElementRect(
			QStyle.SubElement.SE_ItemViewItemText, opt, widget
		)
		painter.drawText(
			text_rect,
			opt.displayAlignment | Qt.AlignmentFlag.AlignVCenter,
			text
		)
		painter.restore()



class BoQs_TableWidget(QTableWidget):
	"""
	Таблица для отображения списка разделов.
	"""
	
	BAR_COLORS = ('#68be5d', '#7b92df', '#f05353')
	
	HEADERS = ("Номер\nВОР", "Наименование", "Статус", 
		"Исполнитель", "Должность", "Дата\nизменения",
		"Доступность", "№ ЛСР", "Файл")

	STATUS_TEXT_COLORS = {
		0: QColor('#C22222'), 
		1: QColor("#0B64C9"), 
		2: QColor('#38A14f')
	}
	
	def __init__(self, parent=None, main_tab=None):
		super().__init__(parent)
		self.total_corrected_pos: int = 0
		self.total_calculated_pos: int = 0
		self.total_pos: int = 0
		self.files: tuple[File_BoQ] = ()
		self.status_view_mode: int[0|1|2] = 0
		
		self.main_tab: MainProjectTab = main_tab
		self.setColumnCount(len(self.HEADERS))
		self.setHorizontalHeaderLabels(self.HEADERS)
		for i in range(self.columnCount()):
			self.horizontalHeader().setSectionResizeMode(i, QHeaderView.ResizeMode.Interactive)
		self.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
		self.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
		self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
		self.customContextMenuRequested.connect(self.on_table_context_menu)
		self.color_delegate = ColorTextDelegate(self)
		self.setItemDelegateForColumn(2, self.color_delegate)
		self.setItemDelegateForColumn(6, self.color_delegate)

 
	@staticmethod
	def _get_segments_size(is_cor_count, is_calc_count, total_count) -> tuple[int, int, int]:
		""" Вычисляет размеры сегментов для статус бара """
		if is_cor_count > is_calc_count:
			seg1 = is_calc_count
			seg2 = is_cor_count - is_calc_count
		else:	#  равны 
			seg1 = is_calc_count
			seg2 = 0

		seg3 = total_count - seg1 - seg2
		return seg1, seg2, seg3
	

	def _set_status_widget(
		self, row: int, obj: File_BoQ,
		is_append_count = False,
	) -> bool:
		"""
		Устанавливает в колонку статуса соответствующий виджет для переданной строки файла
		### Args:
			:row: текущая обрабатываемая строка таблицы
			:obj: текущий обрабатываемый файл таблицы
			:is_append_count: добавлять значения подсчётов позиций к глобальным счётчикам
		### Return:
			`bool` флаг для ресайза колонки
		"""
		if obj.status == 2:
			status = "Готово"
		elif obj.status == 1:
			status = 'Не осмечено'
		else:
			status = "Не готово"

		# Глобальные счётчики — независимо от режима отображения колонки.
		# Глобальный бар должен собираться и в текстовом режиме тоже.
		has_readiness = any(obj.readiness[:3])
		if is_append_count and has_readiness:
			is_cor_count, is_calc_count, total_count = obj.readiness[:3]
			self.total_corrected_pos += is_cor_count
			self.total_calculated_pos += is_calc_count
			self.total_pos += total_count
		
		if self.status_view_mode == 0 or not has_readiness:
			# Убираем возможный старый виджет
			if self.cellWidget(row, 2) is not None:
				self.removeCellWidget(row, 2)

			# Если простой режим или старый файл. 
			# Выводим статус как текст.	
			status_item = QTableWidgetItem(status)
			status_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
			status_item.setData(
				Qt.ItemDataRole.UserRole,
				self.STATUS_TEXT_COLORS.get(obj.status , '#C22222')
			)
			self.setItem(row, 2, status_item)
			return False
		else:
			# статус бар с более детальной информации
			is_cor_count, is_calc_count, total_count = obj.readiness[:3]
			corrected_pct, calculated_pct = obj.readiness[3:]

			readiness = (
				f'Статус: <b>{status}</b>\n'\
				f'\tКорректно: {is_cor_count}/{total_count} ({corrected_pct}%)\n'\
				f'\tОсмечено: {is_calc_count}/{total_count} ({calculated_pct}%)'		
			)
			segs = self._get_segments_size(is_cor_count, is_calc_count, total_count)				

			bar = SegmentedProgressBar(height=10, gap=0)
			bar.setShowLabels(True)
			# режим 1 — сырые значения, режим 2 — проценты
			if self.status_view_mode == 2:
				bar.setLabelMode(bar.MODE_PERCENT)
			else:
				bar.setLabelMode(bar.MODE_VALUE)

			bar.setSegments(segs, self.BAR_COLORS)
			bar.setToolTip(readiness)

			# Контейнер нужен, чтобы выровнять бар по центру ячейки по вертикали:
			# setCellWidget() сам по себе растягивает виджет на всю высоту
			container = QWidget()
			layout = QHBoxLayout(container)
			layout.setContentsMargins(0, 0, 0, 0)
			layout.setSpacing(0)
			layout.addWidget(bar, alignment=Qt.AlignmentFlag.AlignVCenter)
			self.setCellWidget(row, 2, container)
			return True


	def update_table(self, list_BoQs: tuple[File_BoQ]):
		self.files = list_BoQs
		self.setRowCount(len(list_BoQs))
		
		# сумма всех процентов готовности
		self.total_corrected_pos = 0
		self.total_calculated_pos = 0
		self.total_pos = 0

		is_was_progress_bar = False

		for row, obj in enumerate(list_BoQs):
			obj: File_BoQ
			self.setItem(row, 0, QTableWidgetItem(obj.num))
			self.setItem(row, 1, QTableWidgetItem(obj.object_name))

			is_bar = self._set_status_widget(row, obj, is_append_count=True)
			if is_was_progress_bar is False:
				is_was_progress_bar = is_bar
			
			self.setItem(row, 3, QTableWidgetItem(obj.composer))
			self.setItem(row, 4, QTableWidgetItem(obj.composer_position))
			self.setItem(row, 5, QTableWidgetItem(obj.date))
			
			if not obj.is_locked:
				access = 'Доступно'
				access_color = QColor("#38A14F")
			else:
				access = f'Открыт пользователем {obj.active_user}'
				access_color = QColor("#C22222")
			
			access_item = QTableWidgetItem(access)
			access_item.setTextAlignment(Qt.AlignmentFlag.AlignHCenter)
			access_item.setData(Qt.ItemDataRole.UserRole, access_color)
			self.setItem(row, 6, access_item)
			self.setItem(row, 7, QTableWidgetItem(obj.local_estimate))
			self.setItem(row, 8, QTableWidgetItem(obj.path.name))
			
		self.resizeColumnsToContents()

		if is_was_progress_bar:
			self.setColumnWidth(2, 300)


	def setStatusWidgetMode(self, mode: int[0|1|2]):
		"""
		Устанавливает во 2 колонке таблице в соответствии с выбор режима
		mode:
		 - 0 — простые текстовые статусы;
		 - 1 — прогресс-бар с лейблом количества позиций;
		 - 2 — прогресс-бар с лейблом процента готовности.
		"""
		if not self.files:
			return

		if self.status_view_mode == mode:
			return

		last_mode, self.status_view_mode = self.status_view_mode, mode
			
		bar_modes = (1,2)
		is_was_status_bar = False
		for row, file in enumerate(self.files):
			if last_mode in bar_modes and mode in bar_modes: # просто обновляем лейблы
				container = self.cellWidget(row, 2)
				widget = container.findChild(SegmentedProgressBar) if container else None
				if widget is not None:
					widget.toggleLabelMode()		
				continue

			is_bar = self._set_status_widget(row, file)
			if is_was_status_bar is False:
				is_was_status_bar = is_bar

		if last_mode in bar_modes and mode == 0:
			# только если произошло переключение с текста на прогресс-бар 
			self.resizeColumnToContents(2)
		elif last_mode in bar_modes and mode in bar_modes:
			return	# уже ранее отресайзили, сохраняем пользовательские изменения
		else:
			self.setColumnWidth(2, 300)
	
 
	def on_table_context_menu(self, pos):
		# Получаем позицию и индекс ячейки
		index = self.indexAt(pos)
		if not index.isValid():
			return
		# Проверяем, что есть выделенные строки
		if self.rowCount() == 0:
			return
		# Создаём меню
		menu = QMenu(self)

		# Действия, которые всегда доступны (если есть выделение)
		action_open = menu.addAction("Открыть")
		action_open.triggered.connect(self.main_tab.open_file_BoQ)

		action_read_mode_open = menu.addAction('Открыть в режиме чтения')
		action_read_mode_open.triggered.connect(lambda: self.main_tab.open_file_BoQ(read_mode=True))

		action_edit = menu.addAction("Редактировать")
		action_edit.triggered.connect(self.main_tab.edit_selected_BoQ)

		action_delete = menu.addAction("Удалить")
		action_delete.triggered.connect(self.main_tab.delete_selected_BoQ)

		menu.addSeparator()

		action_unlock = menu.addAction("Разблокировать")
		action_unlock.triggered.connect(self.main_tab.unlock_BoQ)

		action_export = menu.addAction("Экспорт")
		action_export.triggered.connect(self.main_tab.export_selected_BoQs)

		menu.addSeparator()

		action_reload = menu.addAction("Обновить список")
		action_reload.triggered.connect(self.main_tab.reload_BoQs_table)

		action_toggle_status_mode_menu = menu.addMenu('Переключить отображение статуса...')
		action_toggle_status_mode0 = action_toggle_status_mode_menu.addAction('Простой режим')
		action_toggle_status_mode0.triggered.connect(lambda: self.setStatusWidgetMode(0)) 
		action_toggle_status_mode1 = action_toggle_status_mode_menu.addAction('Прогресс-бар (кол-во)')
		action_toggle_status_mode1.triggered.connect(lambda: self.setStatusWidgetMode(1)) 
		action_toggle_status_mode2 = action_toggle_status_mode_menu.addAction('Прогресс-бар (%)')
		action_toggle_status_mode2.triggered.connect(lambda: self.setStatusWidgetMode(2)) 

		# Показываем меню в позиции курсора
		menu.exec(self.viewport().mapToGlobal(pos))		



class BoQLogs_TableWidget(QTableWidget):
	"""
	Таблица для отображения реестра изменений текущего выделенного раздела.
	"""
	def __init__(self, parent=None):
		super().__init__(parent)
		self.setColumnCount(2)
		self.setHorizontalHeaderLabels(["Дата", "Событие"])
		self.setColumnWidth(0, 100)
		self.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
		self.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
		self.setWordWrap(True)
		self.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
		self.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
		self.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)


	def update_table(self, log_list):
		self.setRowCount(len(log_list))
		for row, entry in enumerate(log_list):
			self.setItem(row, 0, QTableWidgetItem(entry.get('Date')))
			self.setItem(row, 1, QTableWidgetItem(entry.get('Event')))
		self.resizeRowsToContents()



class BoQ_Dialog(QDialog):
	"""Окно создания/редактирования раздела ВОР"""
	def __init__(self, parent, performers, performers_positions, list_BoQs,
				 edit_mode=False, current_data: File_BoQ | None =None, project = None):
		super().__init__(parent)
		window_name = 'Редактирование раздела ВОР' if edit_mode else 'Создание нового раздела ВОР'
		self.setWindowTitle(window_name)
		self.setModal(True)

		self._template = None
		self.list_BoQs = list_BoQs
		self.edit_mode = edit_mode
		self.project = project
		self.current_data = current_data
		self.isObjectName = edit_mode
		self.isObjectNum = edit_mode

		edit_layout = QHBoxLayout(self)
		left_layout = QVBoxLayout()
		right_layout = QVBoxLayout()

		# Поля ввода
		__file_name_edit = current_data.path.stem if self.edit_mode else '00_Наименование работы'
		__template_BoQs = (
			'01_Подготовительные_работы',
			'02_Земляное_полотно',
			'03_Дорожная_одежда',
			'04_Примыкания_и_пересечения',
			'05_Автобусные_остановки',
			'06_Сопряжения',
			'07_Водоотвод',
			'08_Обустройство',
			'09_Площадка_для_ВЗиС',
			'10_Крайние_опоры',
			'11_Промежуточные_опоры',
			'12_Пролетные_строения',
			'13_Мостовое_полотно',
			'14_Сопряжение_моста_с_насыпью',
			'15_Регуляционные_сооружения',
			'16_Устройство_объездного_моста',
			'17_Устройство_объездной_дороги',
			'18_Разборка_объездного_моста',
			'19_Разборка_объездной_дороги',
			'20_СВСиУ_Рабочие_площадки_Рабочий_мост',
		)
		self._file_name_combobox = QComboBox()
		self._file_name_combobox.addItems(__template_BoQs)
		self._file_name_combobox.setEditable(True)
		self._file_name_combobox.setCurrentText(__file_name_edit)
		self._file_name_combobox.currentTextChanged.connect(self.update_object_name)
		left_layout.addWidget(QLabel('Наименование файла раздела:'))
		left_layout.addWidget(self._file_name_combobox)

		__current_object_name = current_data.object_name if self.edit_mode else ''
		self._object_name_plain = QPlainTextEdit(__current_object_name)
		self._object_name_plain.setPlaceholderText('Наименование раздела работы')
		self._object_name_plain.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
		self._object_name_plain.setMaximumHeight(45)
		self._object_name_plain.textChanged.connect(self._set_flag_isObjectName)

		left_layout.addWidget(QLabel('Наименование раздела:'))
		left_layout.addWidget(self._object_name_plain)

		__current_num = current_data.num if self.edit_mode else ''
		self._num_edit_line = QLineEdit(__current_num)
		self._num_edit_line.setPlaceholderText('ВО-0')
		self._num_edit_line.textChanged.connect(self._set_flag_isObjectNum)
		left_layout.addWidget(QLabel('Номер ведомости:'))
		left_layout.addWidget(self._num_edit_line)

		# Комбобоксы с автодополнением
		performers_list = performers
		performers.sort()
		self._composer_combo_box = QComboBox()
		self._composer_combo_box.addItems(performers_list)
		self._composer_combo_box.setEditable(True)
		completer = QCompleter(performers_list)
		self._composer_combo_box.setCompleter(completer)
		left_layout.addWidget(QLabel('Составил:'))
		left_layout.addWidget(self._composer_combo_box)

		positions_list = performers_positions
		self._composer_positions_combo_box = QComboBox()
		self._composer_positions_combo_box.addItems(positions_list)
		self._composer_positions_combo_box.setEditable(True)
		completer_positions = QCompleter(positions_list)
		self._composer_positions_combo_box.setCompleter(completer_positions)
		if self.edit_mode:
			self._composer_combo_box.setCurrentText(current_data.composer)
			self._composer_positions_combo_box.setCurrentText(current_data.composer_position)
		else:
			self._composer_positions_combo_box.setCurrentText('Ведущий инженер')
		left_layout.addWidget(QLabel('Должность:'))
		left_layout.addWidget(self._composer_positions_combo_box)

		# Дополнительные поля режима редактирования
		if self.edit_mode:
			__current_date = current_data.date
			self._date_edit_line = QLineEdit(__current_date)
			left_layout.addWidget(QLabel('Последняя дата документа:'))
			left_layout.addWidget(self._date_edit_line)

			__current_local_estimate = current_data.local_estimate
			self._local_estimate_edit_line = QLineEdit(__current_local_estimate)
			left_layout.addWidget(QLabel('№ ЛСР:'))
			left_layout.addWidget(self._local_estimate_edit_line)

			# Таблица журнала изменений
			right_layout.addWidget(QLabel('Журнал изменений:'))

			self.logs_table = QTableWidget()
			self.logs_table.setColumnCount(2)
			self.logs_table.setHorizontalHeaderLabels(['Дата', 'Событие'])
			self.logs_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
			self.logs_table.setWordWrap(True)
			self.logs_table.setEditTriggers(QTableWidget.EditTrigger.DoubleClicked | QTableWidget.EditTrigger.EditKeyPressed)
			self.logs_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
			self.logs_table.setItemDelegateForColumn(1, MultilineTextDelegate())

			log_list = current_data.log_list
			self.logs_table.setRowCount(len(log_list))
			for row, entry in enumerate(log_list):
				self.logs_table.setItem(row, 0, QTableWidgetItem(entry.get('Date', '')))
				self.logs_table.setItem(row, 1, QTableWidgetItem(entry.get('Event', '')))
			self.logs_table.resizeRowsToContents()

			right_layout.addWidget(self.logs_table)

			# Кнопки управления журналом
			logs_buttons_layout = QHBoxLayout()
			self.btn_add_log = QPushButton('Добавить запись')
			self.btn_add_log.clicked.connect(self.add_log_row)
			self.btn_remove_log = QPushButton('Удалить запись')
			self.btn_remove_log.clicked.connect(self.remove_log_row)
			logs_buttons_layout.addWidget(self.btn_add_log)
			logs_buttons_layout.addWidget(self.btn_remove_log)
			right_layout.addLayout(logs_buttons_layout)

		# Кнопки
		new_BoQ_buttons = create_ok_cancel_buttons(self, False, 'Применить' if edit_mode else 'Создать')

		left_layout.addWidget(new_BoQ_buttons)

		# Контейнеры для ограничения ширины
		left_container = QWidget()
		left_container.setLayout(left_layout)
		if edit_mode:
			left_container.setMaximumWidth(300)

		right_container = QWidget()
		right_container.setLayout(right_layout)
		right_container.setMinimumWidth(500)

		edit_layout.addWidget(left_container)
		if edit_mode:
			edit_layout.addWidget(right_container)
			edit_layout.setStretchFactor(left_container, 1)
			edit_layout.setStretchFactor(right_container, 2)

	# ------------------------- Методы обновления наименования -------------------------
	def _clear_prohibited_symbols_from_filename(self) -> str | None:
		""" Стирает символы, недопустимые в имени файла """
		PROHIBITED_SYMBOLS = {'/','\\', '*', '?', '"', '<', '>', '|'}
		text = self._file_name_combobox.currentText()
		if not text:
			return
		self._file_name_combobox.blockSignals(True)
		for symb in PROHIBITED_SYMBOLS:
			text = text.replace(symb, '')
		text = text.strip().removesuffix('.')
		self._file_name_combobox.setCurrentText(text)
		self._file_name_combobox.blockSignals(False)
		return text


	def update_object_name(self):
		""" Обновляет имя раздела при выборе имени файла, если оно пустое """
		non_list = {'',' ','-', None, 'None','...', '.'}

		if not self.isObjectName or self._object_name_plain.toPlainText().strip() in non_list:
			filename = text_after(self._file_name_combobox.currentText(),'_').replace('_',' ')
			self._object_name_plain.blockSignals(True)
			self._object_name_plain.setPlainText(filename)
			self._object_name_plain.blockSignals(False)
		
		if not self.isObjectNum or self._num_edit_line.text().strip() in non_list:
			num = text_before(self._file_name_combobox.currentText(),'_')
			num = num[1:] if num.startswith('0') else num
			self._num_edit_line.blockSignals(True)
			self._num_edit_line.setText(f'ВО-{num}')
			self._num_edit_line.blockSignals(False)
		
		
	def _set_flag_isObjectName(self):
		self.isObjectName = True
	
	
	def _set_flag_isObjectNum(self):
		self.isObjectNum = True

	# ------------------------ Методы для управления журналом -------------------------
	def add_log_row(self):
		row = self.logs_table.rowCount()
		self.logs_table.insertRow(row)
		self.logs_table.setItem(row, 0, QTableWidgetItem(self.project.now.strftime("%d.%m.%Y")))
		self.logs_table.setItem(row, 1, QTableWidgetItem(''))


	def remove_log_row(self):
		current_row = self.logs_table.currentRow()
		if current_row >= 0:
			self.logs_table.removeRow(current_row)

	# ---------------------------- Методы основных действий ---------------------------
	def accept(self):
		filename = self._clear_prohibited_symbols_from_filename()
		filenames = [f.path.stem for f in self.list_BoQs]
		if not filename:
			QMessageBox.warning(self, "Ошибка", "Имя файла не может быть пустым.")
			return
		if filename in filenames and not self.edit_mode:
			QMessageBox.information(self, "Внимание!", "Файл с таким именем уже существует.")
			return
		super().accept()


	def get_data(self):
		date = self._date_edit_line.text() if self.edit_mode else self.project.now.strftime("%d.%m.%Y")
		local_estimate = self._local_estimate_edit_line.text() if self.edit_mode else 'Укажите номер ЛСР'
		log_list = []

		if self.edit_mode:
			for row in range(self.logs_table.rowCount()):
				date_item = self.logs_table.item(row, 0)
				event_item = self.logs_table.item(row, 1)
				log_list.append({
					'Date': date_item.text() if date_item else '',
					'Event': event_item.text() if event_item else ''
				})

		output = {
			'FileName': self._file_name_combobox.currentText().strip(),
			'metadata': {
				'ObjectName': self._object_name_plain.toPlainText(),
				'Num': self._num_edit_line.text(),
				'Date': date,
				'Signatures': {
					'Composer': self._composer_combo_box.currentText(),
					'Composer_Position': self._composer_positions_combo_box.currentText()
				},
				'Status': self.current_data.status if self.edit_mode else 0,
				'local_estimate': local_estimate,
				'log_list': log_list,
				'note': self.current_data.note if self.edit_mode else ''
			}
		}
		return output if not self._template else self._template



class ClickableLogoLabel(QLabel):
	"""
	Логотип-картинка.
	Если задан `link` — над логотипом появляется курсор-рука, tooltip с URL,
	и клик левой кнопкой открывает ссылку в системном браузере.
	Без `link` ведёт себя как обычный QLabel
	"""
	clicked = pyqtSignal()


	def __init__(self, resource: str, align, link: str | None = None, parent=None):
		super().__init__(parent)
		self._link = link
		self.setCursor(Qt.CursorShape.PointingHandCursor)

		logo = Path(Icons.resource_path(resource))
		pixmap = QPixmap(str(logo))
		pixmap = pixmap.scaled(
			100, 100,
			Qt.AspectRatioMode.KeepAspectRatio,
			Qt.TransformationMode.SmoothTransformation,
		)
		self.setPixmap(pixmap)
		self.setAlignment(align)

		if link:
			self.setCursor(Qt.CursorShape.PointingHandCursor)
			self.setToolTip(link)
			self.clicked.connect(self._open_link)


	def _open_link(self):
		if self._link:
			QDesktopServices.openUrl(QUrl(self._link))
			

	def mousePressEvent(self, event):
		if event.button() == Qt.MouseButton.LeftButton:
			self.clicked.emit()
		super().mousePressEvent(event)



class HelpDialog(QDialog):
	"""Диалог справки: информация о программе, контакты, реквизиты."""
	def __init__(self, parent=None):
		super().__init__(parent)
		self.setWindowTitle("Справка")
		self.setModal(True)
		self.setWindowIcon(Icons.recolor_icon(Icons.help, QColor("#000000")))
		self._setup_ui()


	def _setup_ui(self):
		main_layout = QVBoxLayout(self)
		main_layout.addWidget(self._build_about_group())
		main_layout.addWidget(self._build_info_group())
		main_layout.addStretch()

		# Центрируем диалог относительно главного окна
		self.setMinimumWidth(650)
		self.setMinimumHeight(750)
		self.adjustSize()

	# -------------------------------- Группа "О программе" -----------------------------
	def _build_about_group(self) -> QGroupBox:
		group = QGroupBox("О программе")
		layout = QVBoxLayout()

		label_layout = QHBoxLayout()

		program_label = ClickableLogoLabel(
			r'UI/resources/icons/ONP-BoQ.svg',
			Qt.AlignmentFlag.AlignRight,
			GITHUB
		)
		label_layout.addWidget(program_label)

		meta_label = self._get_meta()
		label_layout.addWidget(meta_label)
		
		author_label = ClickableLogoLabel(
			r'UI/resources/OldNestling.svg',
			Qt.AlignmentFlag.AlignLeft,
			AUTHOR
		)
		label_layout.addWidget(author_label)

		layout.addLayout(label_layout)


		layout.addWidget(create_separator(QFrame.Shape.HLine))

		about_text = QTextBrowser()
		about_text.setOpenExternalLinks(True)
		about_text.setHtml(f"<p>{ABOUT.replace(chr(10), '<br>')}</p>")
		about_text.setMaximumHeight(120)
		about_text.setMinimumHeight(60)
		layout.addWidget(about_text)
		layout.addStretch()

		group.setLayout(layout)
		return group

	# ------------------------ Группа "Справка и контакты" -------------------------------
	def _build_info_group(self) -> QGroupBox:
		group = QGroupBox("Справка и контакты")
		layout = QVBoxLayout()

		layout.addWidget(self._build_tutorial_label())
		layout.addWidget(self._build_contact_label())

		participants = QLabel(PARTICIPANTS)
		participants.setWordWrap(True)
		layout.addWidget(participants)

		layout.addWidget(create_separator(QFrame.Shape.HLine))

		thanks_label = QLabel(SUPPORT_PLEASE)
		thanks_label.setWordWrap(True)
		thanks_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
		layout.addWidget(thanks_label)

		layout.addWidget(self._build_qr_label())

		group.setLayout(layout)
		return group


	def _build_tutorial_label(self) -> QLabel:
		label = QLabel()
		label.setOpenExternalLinks(True)
		label.setText(TUTORIAL)
		label.setWordWrap(True)
		return label


	def _build_contact_label(self) -> QLabel:
		label = QLabel(COMMUNICATION_AND_RECEIPTS)
		label.setOpenExternalLinks(True)
		label.setWordWrap(True)
		return label


	def _build_qr_label(self) -> QLabel:
		qr_path = Path(Icons.resource_path("UI/resources/donate_qr.png"))
		pixmap = QPixmap(str(qr_path))
		pixmap = pixmap.scaled(
			200, 200,
			Qt.AspectRatioMode.KeepAspectRatio,
			Qt.TransformationMode.SmoothTransformation,
		)
		label = QLabel()
		label.setPixmap(pixmap)
		label.setAlignment(Qt.AlignmentFlag.AlignCenter)
		return label


	def _get_meta(self):
		""" Выводит информацию о наименовании, версии, copyright """
		title = f"<h2>{PROGRAM_NAME}</h2>"
		version = f"<b>Версия:</b> {PROGRAM_VERSION}"
		copyright = f"<i>{COPYRIGHT} (GPLv3)</i>"
		meta = QLabel('<br>'.join((title, version, copyright)))
		meta.setAlignment(Qt.AlignmentFlag.AlignCenter)
		return meta

	# ---------------------------------- Конструктор ------------------------------------
	@classmethod
	def show_help(cls, parent=None):
		"""Создаёт и показывает диалог. Возвращает результат `exec()`."""
		dialog = cls(parent)
		return dialog.exec()