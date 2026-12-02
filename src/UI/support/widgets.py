from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, QRectF, QVariantAnimation, pyqtSignal
from PyQt6.QtGui import QPainter, QColor, QPainterPath, QFont, QFontMetrics, QBrush


class Switch(QWidget):
	"""Кастомный переключатель (слайдер)"""
	toggled = pyqtSignal(bool)  # сигнал, испускаемый при изменении состояния


	def __init__(self, parent=None, checked=False):
		super().__init__(parent)
		self.setFixedSize(30, 15)		  # фиксированный размер
		self._checked = checked			 # начальное состояние
		self.setCursor(Qt.CursorShape.PointingHandCursor)  # курсор-рука


	def paintEvent(self, event):
		"""Отрисовка переключателя"""
		painter = QPainter(self)
		painter.setRenderHint(QPainter.RenderHint.Antialiasing)

		# Цвет фона в зависимости от состояния
		if self._checked:
			bg_color = QColor(76, 175, 80)   # зелёный (включено)
		else:
			bg_color = QColor(204, 204, 204)  # серый (выключено)

		# Рисуем закруглённый фон
		painter.setBrush(QBrush(bg_color))
		painter.setPen(Qt.PenStyle.NoPen)
		painter.drawRoundedRect(0, 0, self.width(), self.height(),
								self.height() / 2, self.height() / 2)

		# Рисуем круглый ползунок (белый кружок)
		margin = 2
		if self._checked:
			# Включён – ползунок справа
			x = self.width() - self.height() + margin
		else:
			# Выключен – ползунок слева
			x = margin
		y = margin
		circle_size = self.height() - 2 * margin
		painter.setBrush(QBrush(QColor(255, 255, 255)))
		painter.drawEllipse(x, y, circle_size, circle_size)

 
	def mousePressEvent(self, event):
		"""Обработка клика – переключение состояния"""
		self._checked = not self._checked
		self.update()					   # перерисовать
		self.toggled.emit(self._checked)	# испустить сигнал


	def isChecked(self):
		"""Возвращает текущее состояние"""
		return self._checked


	def setChecked(self, checked):
		"""Устанавливает состояние программно"""
		if self._checked != checked:
			self._checked = checked
			self.update()



class SegmentedProgressBar(QWidget):
	"""
	Многосегментный прогресс-бар.
	Сегменты делят ширину пропорционально своим значениям.
	Количество сегментов задаётся процедурно.
	Опционально — подписи по центру каждого сегмента.
	"""

	DEFAULT_PALETTE = ["#4CAF50", "#FFC107", "#F44336",
					   "#2196F3", "#9C27B0", "#00BCD4"]

	# поля вокруг текста подписи внутри сегмента
	LABEL_HPADDING = 3
	LABEL_VPADDING = 3

	MODE_VALUE   = 'value'
	MODE_PERCENT = 'percent'

	def __init__(self, height=6, radius=None, gap=2,
				track_color="#2b2b2b", palette=None,
				show_labels=False, label_mode=MODE_VALUE,
				label_color=None, label_font=None,
				auto_expand_for_labels=True,
				parent=None):
		super().__init__(parent)
		self._base_height = height
		self._radius  = radius if radius is not None else height / 2
		self._gap = gap
		self._track_color = QColor(track_color) if track_color else None
		self._palette = [QColor(c) for c in (palette or self.DEFAULT_PALETTE)]

		self._label_color = QColor(label_color) if label_color else QColor("#ffffff")
		self._label_font = label_font
		self._auto_expand = auto_expand_for_labels
		self._show_labels = bool(show_labels)
		if label_mode in (self.MODE_VALUE, self.MODE_PERCENT):
			self._label_mode = label_mode
		else:
			self._label_mode = self.MODE_VALUE
		
		self._values = []		# текущие (анимированные) значения
		self._start_values = []
		self._end_values = []

		# Анимация через интерполяцию списков
		self._anim = QVariantAnimation(self)
		self._anim.setDuration(300)
		self._anim.setStartValue(0.0)
		self._anim.setEndValue(1.0)
		self._anim.valueChanged.connect(self._on_anim_tick)

		#self.setFixedHeight(height)
		self._apply_height()

	# ---------- публичный API ----------
	def setSegments(self, values: list, colors: list =None, animate=False):
		"""values — список весов (любые неотрицательные числа).
		colors — опциональный список цветов; если короче — циклически повторяется.
			Если colors=None, используется внутренняя палитра.
		"""
		values = [max(0.0, float(v)) for v in values]

		if colors is not None:
			self._palette = [QColor(c) for c in colors]

		if animate:
			n = len(values)
			sv = (list(self._values) + [0.0] * n)[:n] if self._values else [0.0] * n
			self._start_values = sv
			self._end_values = values
			self._anim.stop()
			self._anim.start()
		else:
			self._anim.stop()
			self._values = values
			self.update()

	# ---- подписи ----
	def setShowLabels(self, show: bool):
		self._show_labels = bool(show)
		self._apply_height()
		self.update()


	def showLabels(self) -> bool:
		return self._show_labels


	def toggleLabels(self):
		self.setShowLabels(not self._show_labels)


	def setLabelMode(self, mode: str):
		if mode not in (self.MODE_VALUE, self.MODE_PERCENT):
			raise ValueError((
				f'Режим должен быть равен "{self.MODE_VALUE}" или ' \
			    f'"{self.MODE_PERCENT}"'
			))
		self._label_mode = mode
		self.update()


	def labelMode(self) -> str:
		return self._label_mode


	def toggleLabelMode(self):
		self._label_mode = (
			self.MODE_VALUE if self._label_mode == self.MODE_PERCENT else self.MODE_PERCENT
		)
		self.update()
	
	
	def setLabelColor(self, color):
		self._label_color = QColor(color) if color else None
		self.update()


	def setLabelFont(self, font: QFont):
		self._label_font = font
		self._apply_height()
		self.update()

	# ---- значения и оформление ----
	@property
	def values(self) -> list[float]: return list(self._values)


	@values.setter
	def values(self, _values: list|tuple):
		if isinstance(_values, (list, tuple)):
			self._values = list(_values)
			self.update()


	def setGap(self, gap):
		self._gap = int(gap)
		self.update()


	def setRadius(self, radius):
		self._radius = radius
		self.update()


	def setTrackColor(self, color):
		self._track_color = QColor(color) if color else None
		self.update()


	def setPalette(self, colors):
		self._palette = [QColor(c) for c in colors]
		self.update()

	# ---------- отрисовка ----------
	def paintEvent(self, event):
		p = QPainter(self)
		p.setRenderHint(QPainter.RenderHint.Antialiasing)
		p.setPen(Qt.PenStyle.NoPen)

		w, h = self.width(), self.height()
		r = min(self._radius, h / 2)

		# фон-трек
		if self._track_color is not None:
			p.setBrush(self._track_color)
			p.drawRoundedRect(QRectF(0, 0, w, h), r, r)

		# только ненулевые сегменты
		segs = [(v, i) for i, v in enumerate(self._values) if v > 0]
		if not segs:
			return

		total = sum(v for v, _ in segs)
		if total <= 0:
			return

		avail = w - self._gap * (len(segs) - 1)
		if avail <= 0:
			return

		n = len(segs)

		draw_labels = False
		
		if self._show_labels:
			font = self._get_label_font()
			fm = QFontMetrics(font)
			draw_labels = h >= fm.height() + 2 * self.LABEL_VPADDING 

		x = 0.0
		for k, (v, idx) in enumerate(segs):
			seg_w = avail * v / total
			rx = min(r, seg_w / 2)

			# скруглены ТОЛЬКО внешние края бара
			tl = rx if k == 0 else 0.0
			bl = rx if k == 0 else 0.0
			tr = rx if k == n - 1 else 0.0
			br = rx if k == n - 1 else 0.0

			p.setBrush(self._palette[idx % len(self._palette)])
			p.drawPath(self._rounded_rect_path(x, 0.0, seg_w, h, tl, tr, br, bl))

			if draw_labels:
				text = self._format_label(v, total)
				inner_w = seg_w - 2 * self.LABEL_HPADDING
				if text and inner_w > 10:
					elided = fm.elidedText(
						text, Qt.TextElideMode.ElideMiddle, int(inner_w)
					)
					if elided and elided != "…":
						p.setPen(self._label_color)
						p.setFont(font)
						p.drawText(
							QRectF(x, 0, seg_w, h),
							Qt.AlignmentFlag.AlignCenter,
							elided,
						)
						p.setPen(Qt.PenStyle.NoPen)

			x += seg_w + self._gap

	# --------------------------------- вспомогательное ---------------------------------
	def _on_anim_tick(self, t):
		t = float(t)
		n  = max(len(self._start_values), len(self._end_values))
		sv = self._start_values + [0.0] * (n - len(self._start_values))
		ev = self._end_values   + [0.0] * (n - len(self._end_values))
		self._values = [a + (b - a) * t for a, b in zip(sv, ev)]
		self.update()

	
	@staticmethod
	def _rounded_rect_path(x, y, w, h, tl, tr, br, bl) -> QPainterPath:
		"""Прямоугольник с индивидуальными радиусами углов (TL, TR, BR, BL)."""
		path = QPainterPath()
		path.moveTo(x + tl, y)
		# верх
		path.lineTo(x + w - tr, y)
		if tr > 0:
			path.arcTo(x + w - 2 * tr, y, 2 * tr, 2 * tr, 90, -90)
		# право
		if br > 0:
			path.lineTo(x + w, y + h - br)
			path.arcTo(x + w - 2 * br, y + h - 2 * br, 2 * br, 2 * br, 0, -90)
		else:
			path.lineTo(x + w, y + h)
		# низ
		if bl > 0:
			path.lineTo(x + bl, y + h)
			path.arcTo(x, y + h - 2 * bl, 2 * bl, 2 * bl, 270, -90)
		else:
			path.lineTo(x, y + h)
		# лево
		if tl > 0:
			path.lineTo(x, y + tl)
			path.arcTo(x, y, 2 * tl, 2 * tl, 180, -90)
		else:
			path.lineTo(x, y)
		path.closeSubpath()
		return path


	def _get_label_font(self) -> QFont:
		return self._label_font or self.font()


	def _apply_height(self):
		"""Поднимает фиксированную высоту до минимальной, при которой текст влезает."""
		if self._auto_expand and self._show_labels:
			fm = QFontMetrics(self._get_label_font())
			target = max(self._base_height, fm.height() + 2 * self.LABEL_VPADDING)
		else:
			target = self._base_height
		if self.height() != target:
			self.setFixedHeight(target)


	def _format_label(self, v: float, total: float) -> str:
		"""Форматирует подпись для одного сегмента в текущем режиме."""
		if self._label_mode == self.MODE_VALUE:
			# целое — без .0, иначе до 2 знаков с отбросом хвостовых нулей
			int_v = int(v)
			if v == int_v:
				return str(int_v)
			return f'{v:.2f}'.rstrip('0').rstrip('.')

		# режим 'percent'
		if total <= 0:
			return '0%'
		pct = v / total * 100.0
		return f'{pct:.1f}'.rstrip('0').rstrip('.') + '%'
