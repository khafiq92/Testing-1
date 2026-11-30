import ast
import operator

from kivy.app import App
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.utils import get_color_from_hex

BG = "#10243D"
NUMBER_BTN = "#1E3A5F"
OPERATOR_BTN = "#247BA0"
FUNCTION_BTN = "#3D5A80"
EQUALS_BTN = "#F4A259"

OPERATORS = "+−×÷"

# Button layout, row by row (5 rows x 4 columns)
BUTTONS = [
    ["C", "DEL", "%", "÷"],
    ["7", "8", "9", "×"],
    ["4", "5", "6", "−"],
    ["1", "2", "3", "+"],
    ["±", "0", ".", "="],
]

_ALLOWED_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}
_ALLOWED_UNARY = {ast.USub: operator.neg, ast.UAdd: operator.pos}


def _eval_node(node):
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_BINOPS:
        return _ALLOWED_BINOPS[type(node.op)](
            _eval_node(node.left), _eval_node(node.right)
        )
    if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_UNARY:
        return _ALLOWED_UNARY[type(node.op)](_eval_node(node.operand))
    raise ValueError("Unsupported expression")


def calculate(expression):
    """Safely evaluate a calculator expression such as '12×3−4÷2'."""
    python_expr = (
        expression.replace("×", "*").replace("÷", "/").replace("−", "-")
    )
    return _eval_node(ast.parse(python_expr, mode="eval"))


def format_number(value):
    """Show 4 instead of 4.0 and avoid long floating-point tails."""
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            raise ValueError("Not a number")
        value = round(value, 10)
        if value.is_integer() and abs(value) < 1e15:
            return str(int(value))
        return f"{value:.10g}"
    return str(value)


class CalculatorApp(App):

    def build(self):
        self.title = "My Calculator"
        Window.clearcolor = get_color_from_hex(BG)

        self.expression = ""
        self.just_calculated = False

        root = BoxLayout(orientation="vertical", padding=16, spacing=12)
        with root.canvas.before:
            Color(*get_color_from_hex(BG))
            self.bg = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=self._update_bg, size=self._update_bg)

        root.add_widget(Label(
            text="MY CALCULATOR",
            font_size=20,
            color=get_color_from_hex("#B8D9F5"),
            size_hint_y=None,
            height=36,
        ))

        # Small line: the expression being typed
        self.history = Label(
            text="",
            font_size=22,
            color=get_color_from_hex("#B8D9F5"),
            halign="right",
            valign="bottom",
            size_hint_y=0.12,
        )
        self.history.bind(size=self._fit_text)
        root.add_widget(self.history)

        # Big line: current input or result
        self.display = Label(
            text="0",
            font_size=56,
            bold=True,
            color=(1, 1, 1, 1),
            halign="right",
            valign="middle",
            size_hint_y=0.2,
            shorten=True,
            shorten_from="left",
        )
        self.display.bind(size=self._fit_text)
        root.add_widget(self.display)

        grid = GridLayout(cols=4, spacing=10, size_hint_y=0.68)
        for row in BUTTONS:
            for label in row:
                grid.add_widget(self._make_button(label))
        root.add_widget(grid)

        return root

    # ---------- UI helpers ----------

    def _update_bg(self, instance, value):
        self.bg.pos = instance.pos
        self.bg.size = instance.size

    @staticmethod
    def _fit_text(label, size):
        label.text_size = size

    def _make_button(self, label):
        if label == "=":
            color = EQUALS_BTN
        elif label in OPERATORS:
            color = OPERATOR_BTN
        elif label in ("C", "DEL", "%", "±"):
            color = FUNCTION_BTN
        else:
            color = NUMBER_BTN

        button = Button(
            text=label,
            font_size=30,
            bold=True,
            background_normal="",
            background_down="",
            background_color=get_color_from_hex(color),
        )
        button.bind(on_press=self.on_button)
        return button

    def refresh(self):
        self.display.text = self.expression or "0"

    # ---------- Button logic ----------

    def on_button(self, button):
        key = button.text
        if key == "C":
            self.clear()
        elif key == "DEL":
            self.delete()
        elif key == "=":
            self.equals()
        elif key == "%":
            self.percent()
        elif key == "±":
            self.toggle_sign()
        elif key in OPERATORS:
            self.add_operator(key)
        elif key == ".":
            self.add_decimal()
        else:
            self.add_digit(key)

    def clear(self):
        self.expression = ""
        self.history.text = ""
        self.just_calculated = False
        self.refresh()

    def delete(self):
        if self.just_calculated:
            self.clear()
            return
        self.expression = self.expression[:-1]
        self.refresh()

    def _start_fresh_if_needed(self):
        # Typing a number right after "=" starts a new calculation.
        if self.just_calculated or self.expression == "Error":
            self.expression = ""
            self.history.text = ""
            self.just_calculated = False

    def add_digit(self, digit):
        self._start_fresh_if_needed()
        last_number = self._last_number()
        if last_number == "0":
            # Replace a lone leading zero ("0" -> "7", not "07")
            self.expression = self.expression[:-1]
        self.expression += digit
        self.refresh()

    def add_decimal(self):
        self._start_fresh_if_needed()
        last_number = self._last_number()
        if "." in last_number:
            return
        if last_number in ("", "−"):
            self.expression += "0"
        self.expression += "."
        self.refresh()

    def add_operator(self, op):
        if self.expression == "Error":
            self.expression = ""
        self.just_calculated = False
        if not self.expression:
            if op == "−":
                self.expression = "−"
                self.refresh()
            return
        if self.expression[-1] in OPERATORS or self.expression[-1] == ".":
            # Replace the previous operator instead of stacking them
            self.expression = self.expression[:-1]
            if not self.expression:
                return
        self.expression += op
        self.refresh()

    def toggle_sign(self):
        if self.expression == "Error":
            return
        self.just_calculated = False
        number = self._last_number()
        if not number or number == "−":
            return
        start = len(self.expression) - len(number)
        prefix = self.expression[:start]
        if number.startswith("−"):
            # "−7" -> "7", "5×−7" -> "5×7"
            self.expression = prefix + number[1:]
        elif not prefix:
            self.expression = "−" + number          # "7" -> "−7"
        elif prefix[-1] == "−":
            self.expression = prefix[:-1] + "+" + number   # "5−3" -> "5+3"
        elif prefix[-1] == "+":
            self.expression = prefix[:-1] + "−" + number   # "5+3" -> "5−3"
        else:
            self.expression = prefix + "−" + number        # "5×3" -> "5×−3"
        self.refresh()

    def percent(self):
        number = self._last_number()
        if not number or number == "−":
            return
        start = len(self.expression) - len(number)
        prefix = self.expression[:start]
        try:
            value = calculate(number) / 100
            if prefix and prefix[-1] in "+−":
                # Like phone calculators: 200 + 10% -> 200 + 20
                value *= calculate(prefix[:-1])
        except Exception:
            return
        self.expression = self.expression[:start] + format_number(value).replace(
            "-", "−"
        )
        self.just_calculated = False
        self.refresh()

    def equals(self):
        if not self.expression or self.expression == "Error":
            return
        expr = self.expression
        while expr and (expr[-1] in OPERATORS or expr[-1] == "."):
            expr = expr[:-1]
        if not expr:
            return
        try:
            result = format_number(calculate(expr)).replace("-", "−")
        except ZeroDivisionError:
            self.history.text = expr + " ="
            self.expression = "Error"
            self.display.text = "Cannot divide by 0"
            self.just_calculated = True
            return
        except Exception:
            self.history.text = expr + " ="
            self.expression = "Error"
            self.display.text = "Error"
            self.just_calculated = True
            return
        self.history.text = expr + " ="
        self.expression = result
        self.just_calculated = True
        self.refresh()

    def _last_number(self):
        """The number currently being typed at the end of the expression."""
        i = len(self.expression)
        while i > 0 and (self.expression[i - 1].isdigit()
                         or self.expression[i - 1] == "."):
            i -= 1
        # Include a leading minus sign that belongs to the number
        if i > 0 and self.expression[i - 1] == "−" and (
            i == 1 or self.expression[i - 2] in OPERATORS
        ):
            i -= 1
        return self.expression[i:]


if __name__ == "__main__":
    CalculatorApp().run()
