import streamlit as st
import pandas as pd
import math
import numpy as np
from datetime import datetime

st.set_page_config(page_title="DGTox - расчёт ПХДФ по данным DGA", layout="centered")
st.title("Прогноз образования диоксинов и фуранов ПХДД/ПХДФ")

# ---- Блок ввода данных о трансформаторе ----
st.header("1. Информация о трансформаторе")
name = st.text_input("Название / инвентарный номер", value="ТМ-1000/10")
year_commission = st.number_input("Год замены масла", min_value=1950, max_value=2030, value=1980)
age = 2026 - year_commission
st.caption(f"Текущий возраст: {age} лет")

pcb_initial = st.number_input("Начальная концентрация ПХБ (мкг/кг)", min_value=0.001, value=5.000,
                              help="Если точное значение неизвестно, для старого оборудования обычно 5 мкг/кг")
use_custom_k1 = st.checkbox("Использовать собственную константу k1", 
                            help="При включении появится поле для ручного ввода")

if use_custom_k1:
    k1 = st.number_input("Коэффициент k1 (год⁻¹)", 
                         min_value=0.000, value=0.0005, format="%.5f",
                         help="Типовое значение для температур 80–120°C: 0,0005")
else:
    k1 = 0.0005   # типовая константа
    st.caption("Используется типовая константа k1 = 0,0005 год⁻¹")

# ---- Блок ввода DGA (растворённые газы) ----
st.header("2. Результаты анализа растворённых газов (DGA)")
col1, col2 = st.columns(2)
with col1:
    ch4 = st.number_input("CH₄ (мг/кг)", value=70.000)
    c2h2 = st.number_input("C₂H₂ (мг/кг)", value=7.000)
with col2:
    c2h4 = st.number_input("C₂H₄ (мг/кг)", value=60.000)
    c2h6 = st.number_input("C₂H₆ (мг/кг)", value=150.000)
    co = st.number_input("CO (мг/кг)", value=50.000)
    co2 = st.number_input("CO₂ (мг/кг)", value=800.000)

# ---- Расчёт и кнопка ----
if st.button("Рассчитать прогнозную концентрацию ПХДФ"):
    sum_CH = ch4 + c2h6 + c2h4
    # Температура верхних слоёв масла (по условию)
    T_oil = 80   # °C

    # Базовая температура (принимаем комнатную, при которой старение минимально)
    T_ref = 20   # °C

    # Параметры Аррениуса для деградации ПХБ/образования ПХДФ
    Ea = 60000   # Дж/моль (энергия активации)
    R = 8.314    # Дж/(моль·К)

    # Расчёт коэффициента ускорения
    acc = math.exp(Ea / R * (1/(T_ref+273.15) - 1/(T_oil+273.15)))

    # Эффективное время термического воздействия (лет)
    t_eff = age * acc
    predicted_pcdf = k1 * pcb_initial*0.001 * t_eff   # в мкг/кг (если k1 в с⁻¹, нужен перевод размерности, здесь упрощённо)
    # Для корректного перевода: t_eff в секундах, но для демонстрации используем годы
    # правильнее: C_PCDF (мкг/кг) = k1 (год⁻¹) * C_PCB (мг/кг) * t_eff (лет)
    # Поэтому переопределим k1 в год⁻¹, например k1_year = 0.0005
    k1_year = 0.0005   # оценочное значение для температур 80–120°C
    predicted_pcdf_correct = k1_year * pcb_initial * 0.001 *  t_eff * 1000

    st.subheader("Результаты расчёта")
    st.metric("Сумма углеводородных газов (CH₄+C₂H₆+C₂H₄), ppm", f"{sum_CH:.2f}")

    st.metric("Прогнозная концентрация ПХДД/ПХДФ, мкг/кг", f"{predicted_pcdf_correct:.3f}")

    # Сравнение с нормативами
    if predicted_pcdf_correct > 5.000:
        st.error("Превышен порог 5 мкг/кг. Требуются меры по регенерации или утилизации масла.")
    elif predicted_pcdf_correct > 2.000:
        st.warning("Концентрация ПХДД/ПХДФ выше 2 мкг/кг. Рекомендуется усиленный мониторинг и повторный анализ через 6 месяцев.")
    else:
        st.success("Концентрация ПХДД/ПХДФ ниже референтных значений. Оборудование не представляет опасности по диоксинам/фуранам.")

    # Дополнительно – соотношение CO₂/CO
    if co > 0:
        ratio_co2_co = co2 / co
        st.info(f"Отношение CO₂/CO = {ratio_co2_co:.1f} " + 
                ("(свидетельствует о термическом стрессе целлюлозы)" if ratio_co2_co < 3 else "(норма)"))
    
    # Сохранение результата в сессию (опционально)
    if 'history' not in st.session_state:
        st.session_state.history = pd.DataFrame(columns=['Дата', 'Трансформатор', 'ПХДД/ПХДФ_мкг_кг', 'ΣCH_ppm'])
    new_row = pd.DataFrame([{
        'Дата': datetime.today().strftime('%Y-%m-%d'),
        'Трансформатор': name,
        'ПХДД/ПХДФ_мкг_кг': predicted_pcdf_correct,
        'ΣCH_ppm': sum_CH
    }])
    st.session_state.history = pd.concat([st.session_state.history, new_row], ignore_index=True)
    
    st.subheader("История расчётов для этого трансформатора")
    st.dataframe(st.session_state.history)


