# Copyright © 2026 OldNestling
# License: GPLv3 (GNU General Public License Version 3)
#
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

# ==============================  О ПРОЕКТЕ ===================================

# ПРОЕКТ: "ONP: Система ВОР"
# РАЗРАБОТЧИК: OldNestling (OldNestling@yandex.ru)
# GitHub: https://github.com/OldNestling/ONP-Bill_of_Quantities.git

# Данный проект разработан для автоматизации и упрощения составления
# ведомостей объемов работ в дорожно-строительной сфере с выводом данных
# в соответствии с XML-схемой.

# Помимо этого, проект послужил процессу обучения программированию на Python для автора.
# Проект находится в стадии активной разработки, код может требовать рефакторинга.

import sys, traceback, os

from styles import get_css
from UI.project_window import Project_Window
from Core.Utilities import resource_path, get_platform

from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPalette, QColor, QIcon, QFont, QFontDatabase

SYSTEM_PLATFORM = get_platform()

# Исправляем ошибку	18:52:55.052, возникшую на linux: 
# Settings schema 'org.gnome.settings-daemon.plugins.xsettings' 
# does not contain a key named 'antialiasing'
# [1]    10594 IOT instruction (core dumped)  python3.14 main.py
if SYSTEM_PLATFORM.startswith('linux'):
	os.environ["QT_QPA_PLATFORM"] = "xcb"

# ---------- Глобальная ссылка на окно (для обработчика) ----------
_main_window = None

def set_main_window(window):
	global _main_window
	_main_window = window

# ---------- Обработчик ошибок с показом окна ----------
def show_critical_error(error_msg):
	"""Показывает окно с подробным текстом ошибки."""
	msg = QMessageBox()
	msg.setIcon(QMessageBox.Icon.Critical)
	msg.setWindowTitle("Критическая ошибка")
	msg.setText("Произошла необработанная ошибка. Подробности в раскрывающемся блоке.")
	msg.setDetailedText(error_msg)
	msg.setStandardButtons(QMessageBox.StandardButton.Ok)
	msg.exec()


def global_exception_handler(exc_type, exc_value, exc_tb):
	"""Обработчик для sys.excepthook."""
	error_msg = ''.join(traceback.format_exception(exc_type, exc_value, exc_tb))

	# ---- Аварийное преобразование lock-файлов ----
	try:
		if _main_window is not None and _main_window.project is not None:
			_main_window.project.emergency_shutdown()
	except Exception as e:
		print(f"Ошибка при аварийном сохранении: {e}")

	# Показываем окно
	show_critical_error(error_msg)
	# Завершаем приложение после закрытия окна
	QApplication.quit()


# Устанавливаем глобальный перехватчик для исключений вне событий Qt
sys.excepthook = global_exception_handler

# ---------- Класс приложения для перехвата исключений в слотах ----------
class CustomApplication(QApplication):
	def notify(self, receiver, event):
		try:
			return super().notify(receiver, event)
		except SystemExit:
			# штатный выход — не превращаем в «критическую ошибку»
			return False
		except Exception:
			exc_type, exc_value, exc_tb = sys.exc_info()
			try:
				global_exception_handler(exc_type, exc_value, exc_tb)
			except SystemExit:
				pass
			return False

# =======================================================================================

def main():
	app = CustomApplication(sys.argv)

	if SYSTEM_PLATFORM.startswith('linux'):
		# --- Исправление имени программы в доке на Ubuntu
		app.setApplicationName("ONP-BoQ")
		app.setApplicationDisplayName("ONP: Система ВОР") 
		
		# --- Загрузка встроенного шрифта ---
		font_path = resource_path('UI/resources/fonts/MPLUSRounded1c-Regular.ttf')
		font_id = QFontDatabase.addApplicationFont(font_path)

		if font_id != -1:
			# Получаем имя семейства, которое Qt присвоила шрифту
			families = QFontDatabase.applicationFontFamilies(font_id)
			# Создаём шрифт с нужным размером
			app_font = QFont(families[0], 10)
			app.setFont(app_font)
		else:
			app.setFont(QFont("Noto Sans", 10))


	light_palette = app.style().standardPalette()
	# Меняем роли на светлые
	light_palette.setColor(QPalette.ColorRole.Window, QColor('#E1E1E1'))
	light_palette.setColor(QPalette.ColorRole.WindowText, Qt.GlobalColor.black)
	app.setPalette(light_palette)	

	
	app.setStyleSheet(get_css(SYSTEM_PLATFORM.startswith('linux')))

	icon = QIcon(resource_path(r'UI/resources/icons/ONP-BoQ.jpg'))
	app.setWindowIcon(icon)
	window = Project_Window()
	window.setWindowIcon(icon)
	
	set_main_window(window)

	sys.exit(app.exec())


if __name__ == "__main__":
	main()