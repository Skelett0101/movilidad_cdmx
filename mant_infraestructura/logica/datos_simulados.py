from copy import deepcopy
from datetime import date

CATALOGO_MATERIALES = [
    {"id": "MAT-01", "nombre": "Riel de acero UIC-60 (tramo 12 m)", "unidad": "Tramo", "precio": 18500.00},
    {"id": "MAT-02", "nombre": "Durmiente de concreto pretensado", "unidad": "Pieza", "precio": 1450.00},
    {"id": "MAT-03", "nombre": "Balasto triturado basáltico", "unidad": "m³", "precio": 680.00},
    {"id": "MAT-04", "nombre": "Juego de fijaciones elásticas y placas", "unidad": "Set", "precio": 420.00},
    {"id": "MAT-05", "nombre": "Kit de soldadura aluminotérmica", "unidad": "Kit", "precio": 2150.00},
    {"id": "MAT-06", "nombre": "Cable de cobre ranurado para catenaria", "unidad": "Metro", "precio": 390.00},
    {"id": "MAT-07", "nombre": "Aislador polimérico de alta tensión (750V)", "unidad": "Pieza", "precio": 1280.00},
    {"id": "MAT-08", "nombre": "Luminaria LED industrial hermética andén", "unidad": "Pieza", "precio": 1650.00},
    {"id": "MAT-09", "nombre": "Pintura epóxica antideslizante tráfico pesado", "unidad": "Cubeta 19L", "precio": 2890.00},
    {"id": "MAT-10", "nombre": "Concreto hidráulico premezclado f'c=250", "unidad": "m³", "precio": 2450.00},
]

CATALOGO_MAQUINARIA = [
    {"id": "MAQ-01", "nombre": "Grúa hidráulica bivial (vía/carretera)", "unidad": "Hora", "precio": 3800.00},
    {"id": "MAQ-02", "nombre": "Camión grúa articulado Hiab 12 ton", "unidad": "Hora", "precio": 2400.00},
    {"id": "MAQ-03", "nombre": "Bateadora y alineadora hidráulica de vía", "unidad": "Hora", "precio": 4500.00},
    {"id": "MAQ-04", "nombre": "Cortadora abrasiva de riel a gasolina", "unidad": "Turno", "precio": 950.00},
    {"id": "MAQ-05", "nombre": "Planta soldadora portátil de arco eléctrico", "unidad": "Turno", "precio": 1100.00},
    {"id": "MAQ-06", "nombre": "Plataforma elevadora telescópica p/ catenaria", "unidad": "Hora", "precio": 1750.00},
    {"id": "MAQ-07", "nombre": "Torre de iluminación autónoma nocturna", "unidad": "Turno", "precio": 850.00},
]

CATALOGO_COMBUSTIBLES = [
    {"id": "CMB-01", "nombre": "Gasolina Magna (vehículos y cortadoras)", "unidad": "Litro", "precio": 24.20},
    {"id": "CMB-02", "nombre": "Gasolina Premium (plantas y equipo ligero)", "unidad": "Litro", "precio": 26.10},
    {"id": "CMB-03", "nombre": "Diésel industrial (grúas y bateadora)", "unidad": "Litro", "precio": 25.60},
    {"id": "CMB-04", "nombre": "Carga oxígeno / acetileno para oxicorte", "unidad": "Carga", "precio": 1350.00},
    {"id": "CMB-05", "nombre": "Grasa grafitada para aparatos de cambio de vía", "unidad": "Cubeta", "precio": 1480.00},
]

PERSONAL_INICIAL = [
    {
        "id": "PER-01",
        "nombre": "Ing. Diego Alberto Tovar Jácome",
        "puesto": "Coordinador de Vías y Aparatos de Cambio",
        "cuadrilla": "Cuadrilla Alfa - Vías",
        "turno": "Nocturno (23:30 - 04:30)",
        "certificacion": "Seguridad en Vía Energizada 750V CD",
        "estado": "En campo",
    },
    {
        "id": "PER-02",
        "nombre": "Ing. Daniel Ulises Solís Vilchis",
        "puesto": "Supervisor de Instalaciones Fijas y Catenaria",
        "cuadrilla": "Cuadrilla Beta - Electromecánica",
        "turno": "Nocturno (23:30 - 04:30)",
        "certificacion": "Trabajo en Alturas y Alta Tensión",
        "estado": "Disponible",
    },
    {
        "id": "PER-03",
        "nombre": "Ing. Emiliano Vicenteño Aguilar",
        "puesto": "Jefe de Obra Civil, Estaciones y Costos",
        "cuadrilla": "Cuadrilla Gamma - Obra Civil",
        "turno": "Matutino (06:00 - 14:00)",
        "certificacion": "Operación de Grúa Hidráulica y Estructuras",
        "estado": "Disponible",
    },
    {
        "id": "PER-04",
        "nombre": "Mtro. Héctor Morales Ríos",
        "puesto": "Especialista en Soldadura Aluminotérmica",
        "cuadrilla": "Cuadrilla Alfa - Vías",
        "turno": "Nocturno (23:30 - 04:30)",
        "certificacion": "Soldadura de Riel UIC-60",
        "estado": "Guardia nocturna",
    },
    {
        "id": "PER-05",
        "nombre": "Téc. Valeria Mendoza Cruz",
        "puesto": "Técnica en Señalización y Balizas de Vía",
        "cuadrilla": "Cuadrilla Delta - Señalización",
        "turno": "Vespertino (14:00 - 22:00)",
        "certificacion": "Enclavamientos y Circuitos de Vía",
        "estado": "Disponible",
    },
    {
        "id": "PER-06",
        "nombre": "Téc. Jorge Luis Ramírez Soto",
        "puesto": "Operador de Grúa Bivial y Maquinaria Pesada",
        "cuadrilla": "Cuadrilla Maquinaria Pesada",
        "turno": "Nocturno (23:30 - 04:30)",
        "certificacion": "Licencia Federal y Grúa Bivial",
        "estado": "En campo",
    },
]

HORARIOS_INICIALES = [
    {
        "folio": "MNT-2026-101",
        "instalacion": "Línea 1 · Interestación Pantitlán - Zaragoza (Vía 1)",
        "categoria": "Vías y Aparatos de Vía",
        "tipo": "Preventivo",
        "fecha": "2026-12-03",
        "hora_inicio": "00:15",
        "hora_fin": "04:15",
        "ventana": "Nocturna (Corte de tracción)",
        "responsable": "Ing. Diego Alberto Tovar Jácome",
        "estado": "Programado",
    },
    {
        "folio": "MNT-2026-102",
        "instalacion": "Tren Ligero · Tramo Estadio Azteca - Huipulco",
        "categoria": "Catenaria y Subestaciones",
        "tipo": "Correctivo",
        "fecha": "2026-12-02",
        "hora_inicio": "00:30",
        "hora_fin": "04:00",
        "ventana": "Nocturna (Corte de tracción)",
        "responsable": "Ing. Daniel Ulises Solís Vilchis",
        "estado": "En curso",
    },
    {
        "folio": "MNT-2026-103",
        "instalacion": "Estación Terminal Tasqueña · Andenes A y B",
        "categoria": "Estaciones y Obra Civil",
        "tipo": "Preventivo",
        "fecha": "2026-12-04",
        "hora_inicio": "07:00",
        "hora_fin": "13:30",
        "ventana": "Diurna controlada (Acordonamiento)",
        "responsable": "Ing. Emiliano Vicenteño Aguilar",
        "estado": "Programado",
    },
    {
        "folio": "MNT-2026-104",
        "instalacion": "Línea 3 · Aparato de Cambio de Vía Indios Verdes",
        "categoria": "Señalización y Control",
        "tipo": "Correctivo",
        "fecha": "2026-12-01",
        "hora_inicio": "00:10",
        "hora_fin": "04:20",
        "ventana": "Nocturna (Corte de tracción)",
        "responsable": "Téc. Valeria Mendoza Cruz",
        "estado": "Completado",
    },
]

COSTOS_INICIALES = [
    {
        "folio_costo": "COT-INF-001",
        "orden": "MNT-2026-101 · Línea 1 · Interestación Pantitlán - Zaragoza (Vía 1)",
        "fecha": "2026-12-02",
        "items": [
            {"tipo": "Material", "nombre": "Riel de acero UIC-60 (tramo 12 m)", "unidad": "Tramo", "cantidad": 2, "precio_unit": 18500.00, "subtotal": 37000.00},
            {"tipo": "Material", "nombre": "Durmiente de concreto pretensado", "unidad": "Pieza", "cantidad": 8, "precio_unit": 1450.00, "subtotal": 11600.00},
            {"tipo": "Maquinaria", "nombre": "Grúa hidráulica bivial (vía/carretera)", "unidad": "Hora", "cantidad": 3, "precio_unit": 3800.00, "subtotal": 11400.00},
            {"tipo": "Combustible", "nombre": "Diésel industrial (grúas y bateadora)", "unidad": "Litro", "cantidad": 65, "precio_unit": 25.60, "subtotal": 1664.00},
        ],
        "subtotal": 61664.00,
        "iva": 9866.24,
        "total": 71530.24,
    },
    {
        "folio_costo": "COT-INF-002",
        "orden": "MNT-2026-102 · Tren Ligero · Tramo Estadio Azteca - Huipulco",
        "fecha": "2026-12-02",
        "items": [
            {"tipo": "Material", "nombre": "Cable de cobre ranurado para catenaria", "unidad": "Metro", "cantidad": 45, "precio_unit": 390.00, "subtotal": 17550.00},
            {"tipo": "Material", "nombre": "Aislador polimérico de alta tensión (750V)", "unidad": "Pieza", "cantidad": 4, "precio_unit": 1280.00, "subtotal": 5120.00},
            {"tipo": "Maquinaria", "nombre": "Plataforma elevadora telescópica p/ catenaria", "unidad": "Hora", "cantidad": 4, "precio_unit": 1750.00, "subtotal": 7000.00},
            {"tipo": "Combustible", "nombre": "Gasolina Magna (vehículos y cortadoras)", "unidad": "Litro", "cantidad": 30, "precio_unit": 24.20, "subtotal": 726.00},
        ],
        "subtotal": 30396.00,
        "iva": 4863.36,
        "total": 35259.36,
    },
]

REPORTES_INICIALES = [
    {
        "folio": "REP-INF-001",
        "fecha": "2026-12-01",
        "horario": "00:10 - 04:20 hrs",
        "instalacion": "MNT-2026-104 · Línea 3 · Aparato de Cambio de Vía Indios Verdes",
        "acciones": (
            "Inspección ultrasónica de agujas de cambio, desarme de tirantes desgastados, "
            "alineación geométrica de trocha (1,435 mm), lubricación profunda con grasa grafitada "
            "y pruebas de enclavamiento eléctrico con puesto central de control."
        ),
        "comparativa": [
            {"pedido": "Se pidió: 4 Set de Juego de fijaciones elásticas", "ocupado": "Se ocupó: 4 Set completos en agujas"},
            {"pedido": "Se pidió: 1 Cubeta de Grasa grafitada", "ocupado": "Se ocupó: 0.75 Cubeta aplicada"},
            {"pedido": "Se pidió: 30 Litro de Gasolina Magna", "ocupado": "Se ocupó: 25 Litro en cortadora y planta"},
        ],
        "personal_cargo": "Ing. Diego Alberto Tovar Jácome, Téc. Valeria Mendoza Cruz (Cuadrilla Alfa y Delta)",
        "costo_reportado": 6565.00,
        "resultado": "Liberado para operación normal",
        "enviado_a": "Tráfico y control",
    },
]


def inicializar_sesion_infra(session):
    """Carga los datos simulados en la sesión del usuario si aún no existen."""
    if "infra_personal" not in session:
        session["infra_personal"] = deepcopy(PERSONAL_INICIAL)
    if "infra_horarios" not in session:
        session["infra_horarios"] = deepcopy(HORARIOS_INICIALES)
    if "infra_costos" not in session:
        session["infra_costos"] = deepcopy(COSTOS_INICIALES)
    if "infra_carrito_costo" not in session:
        session["infra_carrito_costo"] = []
    if "infra_reportes" not in session:
        session["infra_reportes"] = deepcopy(REPORTES_INICIALES)


def obtener_catalogo_por_tipo(tipo):
    if tipo == "Material":
        return CATALOGO_MATERIALES
    if tipo == "Maquinaria":
        return CATALOGO_MAQUINARIA
    if tipo == "Combustible":
        return CATALOGO_COMBUSTIBLES
    return []