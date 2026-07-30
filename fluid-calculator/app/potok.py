import os
from flask import Flask, render_template, request
import math

app = Flask(__name__, template_folder='templates')

# Параметры жидкостей (кинематическая вязкость при 20°C)
FLUIDS = {
    "water": {
        "name": "Вода",
        "nu": 1.0e-6,
        "nu_display": "1.0×10⁻⁶"
    },
    "gasoline": {
        "name": "Бензин (АИ-95)",
        "nu": 0.8e-6,
        "nu_display": "0.8×10⁻⁶"
    },
    "diesel": {
        "name": "Дизельное топливо",
        "nu": 3.6e-6,
        "nu_display": "3.6×10⁻⁶"
    },
    "oil": {
        "name": "Масло моторное (10W-40)",
        "nu": 115.0e-6,
        "nu_display": "115×10⁻⁶"
    }
}

def flow_rate(d_mm, L_m, H_m, nu):
    """Расчёт скорости и расхода жидкости через шланг"""
    d = d_mm / 1000.0  # Перевод в метры
    g = 9.81
    zeta = 1.2  # Местные сопротивления (вход + изгиб)
    delta = 0.01e-3  # Шероховатость шланга (10 мкм)

    # Начальное приближение скорости (без учёта трения)
    v = math.sqrt(2 * g * H_m)
    
    # Итерационный расчёт с учётом коэффициента трения
    for _ in range(50):
        Re = v * d / nu if v > 0 else 0
        
        if Re < 2300:
            # Ламинарный режим (формула Пуазейля)
            lam = 64.0 / Re if Re > 0 else 0
        else:
            # Турбулентный режим (формула Альтшуля)
            lam = 0.11 * ((68.0 / Re) + (delta / d)) ** 0.25

        # Уравнение Бернулли с потерями
        v_new = math.sqrt(2 * g * H_m / (1.0 + lam * L_m / d + zeta))

        # Критерий сходимости
        if abs(v_new - v) < 1e-6:
            v = v_new
            break
            
        # Демпфирование для устойчивости
        v = 0.5 * v + 0.5 * v_new

    # Расход в л/с
    Q = v * math.pi * (d ** 2) / 4.0 * 1000.0
    regime = "ламинарный" if Re < 2300 else "турбулентный"
    
    return {
        'v': round(v, 3),
        'Re': int(Re),
        'regime': regime,
        'Q': round(Q, 4),
        'Q_min': round(Q * 60, 2)
    }

def format_time(seconds):
    """Форматирование времени в минуты и секунды"""
    if seconds < 0 or math.isinf(seconds):
        return "—"
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes} мин {secs:02d} сек" if minutes > 0 else f"{secs} сек"

@app.route('/', methods=['GET', 'POST'])
def index():
    """Главная страница калькулятора"""
    params = {
        'd_mm': 10,
        'l_m': 1.2,
        'h_m': 0.25,
        'volumes': '5, 10, 20',
        'fluid': 'water'
    }
    result = None
    
    if request.method == 'POST':
        try:
            params['d_mm'] = float(request.form.get('d_mm', 10))
            params['l_m'] = float(request.form.get('l_m', 1.2))
            params['h_m'] = float(request.form.get('h_m', 0.25))
            params['fluid'] = request.form.get('fluid', 'water')
            volumes_str = request.form.get('volumes', '5, 10, 20')
            
            # Парсинг объёмов с фильтрацией
            volumes = [float(x.strip()) for x in volumes_str.split(',') if float(x.strip()) > 0]
            if not volumes:
                volumes = [5.0, 10.0, 20.0]
                
        except ValueError:
            volumes = [5.0, 10.0, 20.0]
        
        # Получаем параметры жидкости
        fluid_data = FLUIDS.get(params['fluid'], FLUIDS['water'])
        
        # Расчёт
        calc_result = flow_rate(params['d_mm'], params['l_m'], params['h_m'], fluid_data['nu'])
        calc_result['fluid_name'] = fluid_data['name']
        calc_result['nu_display'] = fluid_data['nu_display']
        
        # Расчёт времени для каждого объёма
        calc_result['times'] = [
            {
                'volume': V,
                'seconds': round(V / calc_result['Q'], 1) if calc_result['Q'] > 0 else 0,
                'formatted': format_time(V / calc_result['Q']) if calc_result['Q'] > 0 else '—'
            }
            for V in volumes
        ]
        
        result = calc_result
    
    # Рендерим шаблон из файла templates/index.html
    return render_template('index.html', params=params, result=result, fluids=FLUIDS)

if __name__ == '__main__':
    app.run(
        host=os.environ.get('APP_HOST', '0.0.0.0'),
        port=int(os.environ.get('APP_PORT', 5000)),
        debug=False
    )