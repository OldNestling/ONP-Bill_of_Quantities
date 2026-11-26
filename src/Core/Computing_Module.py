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

import math, re
from .Utilities import convert_value, text_after, clearing_string, decimal_round

ERROR_MASSAGE = '#ОШИБКА'

# ---------------------------------------------------------------------------------------
# ================================= Вычислительный модуль ===============================
# ---------------------------------------------------------------------------------------
# Данный модуль используется для вычисления формул позиций в ведомости объемов работ.
# Импортируется в BoQ.py и work_tab_support.py

# Содержит функции запроса к библиотеке проекта, пользовательские функции и общий
# вычислитель функций
#---------------------------------------------------------------------------------------


def get_all_alias_request(text) -> list[str]:
	""" Получает список обращений к библиотеке проекта, декорированных начальным символом `@` """
	PATTERN = r'@[^\s.,+\-*/()]+(?:\.[^\s.,+\-*/()]+)+'
	matches = re.findall(PATTERN, text)
	return matches


def fix_older_alias_for_source_note(text: str) -> str:
	""" Раньше у источников было только одно поле примечания.
	По просьбе пользователей было добавлено второе, и в старых версиях файлов
	возникла необходимость привести псевдоним первого примечания к нумерованному виду
	"""
	fixed_text = text
	aliases: list[str] = get_all_alias_request(fixed_text)
	aliases = list(
		filter(
			lambda a: (a.lower().startswith('@ви') and a.lower().endswith('.прим')),
			aliases
		)
	)
	for alias in aliases:
		fixed_text = fixed_text.replace(alias, alias+'1')

	return fixed_text


def get_from_library(alias: str, library: dict) -> str:
	"""
	Возвращает значение по строке-запросу

	Ars:
		:alias: текстовый запрос с декоратором @ и ключами к словарям, записанными через точку

	Returns:
		:str: значение из библиотеки проекта или отчёт об ошибке
	"""
	keys = text_after(alias, '@').lower().replace(';', '').split('.')

	value = library
	for depth, key in enumerate(keys, start=1):
		if isinstance(value, dict):
			if key not in value:
				return f'[Ошибка запроса в сегменте {depth}]'
			value = value[key]
		elif isinstance(value, list):
			return ' '.join(map(str, value))
		else:
			return f'[{value}]'	# чтобы сразу было видно, что это fallback

	if isinstance(value, dict):
		return '[Ошибка: не полный ключ]'
	if isinstance(value, list):	# по архитектуре так быть не может, но на всякий
		return ' '.join(map(str, value))
	return str(value)


def extract_numbers_from_string(text):
	"""
	Извлекает все полные числа из строки.

	Аргументы:
		text (str): Входная строка с числами, отделенными пробелами

	Возвращает:
		list: Список чисел (int или float)
	"""
	# Регулярное выражение для поиска чисел
	pattern = r'[-+]?\d+(?:\.\d+)?'

	# Находим все совпадения
	matches = re.findall(pattern, text)

	# Преобразуем найденные строки в числа
	numbers = []
	for match in matches:
		try:
			# Пробуем преобразовать в float, затем проверяем, целое ли
			float_value = float(match)
			if float_value.is_integer():
				numbers.append(int(float_value))
			else:
				numbers.append(float_value)
		except ValueError:
			# Если преобразование не удалось, пропускаем
			continue

	return numbers


def find_args(text: str, args_count: int):
	""" Ищет аргументы для формулы по разделителю ";"
	- :text: сырая строка для расчленения
	- :args_count: сколько сегментов аргументации нужно найти
	"""
	""" В табличном редакторе все аргументы изначально являются текстом,
	а потому  могут перебивать порядок аргументов, эта функция нужна для простоты
	 вместо разбиения по символу и передачи в пользовательские функции"""
	MARKER = '\x00'  # непечатаемый символ, который вряд ли встретится в данных
	processed = text.replace('";"', MARKER)

	# Разбиваем по настоящим разделителям ';'
	parts = processed.split(';')
	parts_count = len(parts)

	if parts_count < args_count:
		return

	args = []
	count = 0
	for _ in range(parts_count):
		if count + 1 == args_count and parts_count > 1:
			args.insert(0, ' '.join(parts).strip())
			break
		args.insert(0, parts.pop().strip())
		count += 1

	args = [arg.replace(MARKER, ';') for arg in args]
	return args

# ---------------------------- Пользовательские функции ---------------------------------

def sum_numbers(array: str):
	''' Аналог  функции СУММ()'''
	args = array.split(';')
	args = [convert_value(val) for val in args]
	if len(args) == 1 and isinstance(args[0], str):
		numbers = args[0].split(',')
		nums = []
		for n in numbers:
			nums.append(float(n))
		res = sum(nums)
	else:
		res = sum(args)
	return res


def extract_number(string: str):
	"""извлекает i-ое число из строки. """
	string = string.replace('(',' ').replace(')',' ')
	args = find_args(string, 2)
	if args is None or len(args) != 2:
		return ERROR_MASSAGE
	text, i = args
	try:
		i = int(i)
	except Exception:
		return ERROR_MASSAGE
	numbers = extract_numbers_from_string(str(text))
	if not numbers:
		return '#ПУСТО'
	if 1 <= i <= len(numbers):
		return numbers[i - 1]
	else:
		return ERROR_MASSAGE


def text_before_func(string: str):
	"""
	Аналог функции ТЕКСТДО()

	Args:
		text (str): исходный текст.
		part (str): искомый фрагмент.
		match (int): номер вхождения фрагмента (начиная с 1).

	Returns:
		str: текст до указанного вхождения или 'Ошибка!' при ошибке.
	"""
	args = find_args(string, 3)
	if args is None or len(args) != 3:
		return ERROR_MASSAGE
	text, part, m = args

	try:
		m = int(m)
	except Exception:
		return ERROR_MASSAGE
	# Проверяем корректность match
	if m < 1:
		return ERROR_MASSAGE

	# Находим все позиции вхождений фрагмента
	positions = []
	start = 0
	while True:
		pos = text.find(part, start)
		if pos == -1:  # больше вхождений нет
			break
		positions.append(pos)
		start = pos + 1  # ищем следующее вхождение

	# Проверяем, достаточно ли вхождений
	if len(positions) < m:
		return '#ОШИБКА ДИАПОЗОНА'

	# Возвращаем текст до нужного вхождения
	target_pos = positions[m - 1]
	return text[:target_pos]


def text_after_func(string: str) -> str:
	"""
	Аналог функции ТЕКСТПОСЛЕ()

	Args:
		text (str): исходный текст.
		part (str): искомый фрагмент.
		match (int): номер вхождения фрагмента (начиная с 1).

	Returns:
		str: текст после указанного вхождения или 'Ошибка!' при ошибке.
	"""
	args = find_args(string, 3)
	if args is None or len(args) != 3:
		return ERROR_MASSAGE

	text, part, m = args
	# Проверяем корректность match

	try:
		m = int(m)
	except Exception:
		return ERROR_MASSAGE

	if m == 0:
		return 'Ошибка!'
	elif m == -1:
		inv: str = text[::-1]
		idx = inv.find(part)
		idx = len(text) - idx
		return text[idx:]

	# Находим все позиции вхождений фрагмента
	positions = []
	start = 0
	while True:
		pos = text.find(part, start)
		if pos == -1:  # больше вхождений нет
			break
		positions.append(pos)
		start = pos + 1  # ищем следующее вхождение

	# Проверяем, достаточно ли вхождений
	if len(positions) < m:
		print(f'Ошибка: найдено только {len(positions)} вхождений, запрошено: {m}')
		return 'Ошибка!'

	# Возвращаем текст до нужного вхождения
	target_pos = positions[m - 1]
	return text[target_pos+len(part):]


def calculate_segment(text):
	text = clearing_string(text).replace('^', '**')

	# либо просто пытаемся вычислить содержимое,
	# либо вычисляем с округлением
	args = find_args(text, 2)

	try:
		if args is None:
			return eval(text, {"__builtins__": None})
		elif len(args) == 2:
			precision = convert_value(args[1])

			if not isinstance(precision, int): return text

			res = eval(args[0], {"__builtins__": None})
			return decimal_round(res, precision)
		else:
			return text

	except:
		return text


def round_func(string: str):
	""" Функция округления из запроса-строки """
	args = find_args(string, 2)
	if args is None or len(args) != 2:
		return ERROR_MASSAGE

	val, m = args
	# Проверяем корректность match
	try:
		val = convert_value(val)
		m = int(m)
		return decimal_round(val, m)
	except Exception:
		return ERROR_MASSAGE


def ceil_to_precision(x, ndigits=0):
	if ndigits == 0:
		return math.ceil(x)
	factor = 10 ** ndigits
	return math.ceil(x * factor) / factor


def round_up(string:str):
	""" Функция округления вверх """
	args = string
	if args is None or len(args) != 2:
		return ERROR_MASSAGE
	val, m = args
	try:
		val = convert_value(val)
		m = int(m)
		return ceil_to_precision(val, m)
	except Exception:
		return ERROR_MASSAGE


def floor_to_precision(x, ndigits=0):
	if ndigits == 0:
		return math.floor(x)
	factor = 10 ** ndigits
	return math.floor(x*factor) / factor


def round_down(string:str):
	""" Функция округления вниз """
	args = string
	if args is None or len(args) != 2:
		return ERROR_MASSAGE
	val, m = args
	try:
		val = convert_value(val)
		m = int(m)
		return floor_to_precision(val, m)
	except Exception:
		return ERROR_MASSAGE


def get_pi(*args):
	return math.pi


def get_pow(string: str):
	args = find_args(string, 2)
	if args is None or len(args) != 2:
		return ERROR_MASSAGE
	val, exp = args
	try:
		val = convert_value(val)
		exp = convert_value(exp)
	except Exception:
		return ERROR_MASSAGE
	return pow(val, exp)


def get_sqrt(val: str):
	try:
		val = convert_value(val)
	except Exception:
		return ERROR_MASSAGE
	return	math.sqrt(val)


def get_circle_area(r: str):
	try:
		r = convert_value(r)
	except Exception:
		return ERROR_MASSAGE
	return math.pi*r**2


def get_circle_length(r: str):
	try:
		r = convert_value(r)
	except Exception:
		return ERROR_MASSAGE
	return 2*math.pi*r


def get_cylinder_area(string: str):
	args = find_args(string, 2)
	if args is None or len(args) != 2:
		return ERROR_MASSAGE
	r, h = args
	try:
		r = convert_value(r)
		h = convert_value(h)
	except Exception:
		return ERROR_MASSAGE
	return 2*math.pi*r*h


def get_cylinder_volume(string: str):
	args = find_args(string, 2)
	if args is None or len(args) != 2:
		return ERROR_MASSAGE
	r, h = args
	try:
		r = convert_value(r)
		h = convert_value(h)
	except Exception:
		return ERROR_MASSAGE


def get_sin(val):
	try:
		val = convert_value(val)
	except Exception:
		return ERROR_MASSAGE
	return math.sin(val)


def get_cos(val):
	try:
		val = convert_value(val)
	except Exception:
		return ERROR_MASSAGE
	return math.cos(val)


def get_rad(val):
	try:
		val = convert_value(val)
	except Exception:
		return ERROR_MASSAGE
	return math.radians(val)


def get_deg(val):
	try:
		val = convert_value(val)
	except Exception:
		return ERROR_MASSAGE
	return math.degrees(val)

# ---------------------------- Вычислитель формул ---------------------------------

# Пользовательские функции
FUNCTIONS = {
		'СТЕПЕНЬ': get_pow,
		'КОРЕНЬ': get_sqrt,
		"ИЗВЛЕЧЬ": extract_number,
		"СУММ": sum_numbers,
		"ТЕКСТДО": text_before_func,
		"ТЕКСТПОСЛЕ": text_after_func,
		"ВЫЧИСЛИТЬ": calculate_segment,
		"ОКРУГЛ": round_func,
		'ОКРУГЛ_ЦЕЛ_ВВЕРХ': round_up,
		'ОКРУГЛ_ЦЕЛ_ВНИЗ': round_down,
		"ПЛ_КРУГА": get_circle_area,
		'ДЛН_КРУГА': get_circle_length,
		'ПОВ_ЦИЛИНДРА': get_cylinder_area,
		'ОБЪЕМ_ЦИЛИНДРА': get_cylinder_volume,
		'ПИ': get_pi,
		'sin': get_sin,
		'cos': get_cos,
		'РАД': get_rad,
		'ГРАД': get_deg
	}


# Заранее собираем паттерн для имён функций
func_pattern = '|'.join(re.escape(name) for name in FUNCTIONS.keys())


def eval_functions(s: str):
	"""
	Рекурсивно вычисляет пользовательские функции в строке.
	Возвращает результат вычисления (число, строку) или None при ошибке.
	"""

	try:
		# Пока есть вхождения функций
		while True:
			# Ищем имя функции, за которым следует '('
			match = re.search(rf'({func_pattern})\s*\(', s)
			if not match:
				break

			func_name = match.group(1)
			start = match.start()
			paren_pos = match.end() - 1   # позиция символа '('

			# Ищем парную закрывающую скобку с учётом вложенности
			depth = 1
			i = paren_pos + 1
			while i < len(s) and depth > 0:
				if s[i] == '(':
					depth += 1
				elif s[i] == ')':
					depth -= 1
				i += 1

			if depth != 0:
				# Не найдена парная скобка — синтаксическая ошибка, ничего не заменяем
				break

			end = i                     # позиция после закрывающей ')'
			args_str = s[paren_pos + 1:end - 1]

			# Проверяем, известна ли функция
			if func_name not in FUNCTIONS:
				# Неизвестная функция → возвращаем None (не ломаем программу)
				return '#ФУНКЦИЯ'

			# Рекурсивно обрабатываем аргументы (внутри args_str могут быть другие функции)
			args_processed = eval_functions(args_str)
			if args_processed is None:
				return None

			# Вызываем пользовательскую функцию
			try:
				result = FUNCTIONS[func_name](args_processed)
			except Exception:
				return None

			# Подставляем результат вместо вызова функции
			s = s[:start] + str(result) + s[end:]
		return s

	except Exception:
		# Любая непредвиденная ошибка — возвращаем None
		return None