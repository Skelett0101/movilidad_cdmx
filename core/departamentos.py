# Catálogo de departamentos. Solo el Líder edita este archivo.
DEPARTAMENTOS = {
    'trafico': {'app': 'trafico_control', 'nombre': 'Tráfico y control', 'color': '#0059A6', 'on': '#FFFFFF',
             'url': '/trafico/', 'descripcion': 'Horarios, estaciones, tarjetas, saldo y recargas.'},
    'operativo': {'app': 'personal_operativo', 'nombre': 'Personal operativo de ruta', 'color': '#009A44', 'on': '#FFFFFF',
             'url': '/operativo/', 'descripcion': 'Credenciales de operadores, unidades y turnos.'},
    'atencion': {'app': 'atencion_usuario', 'nombre': 'Atención al usuario', 'color': '#4FBFE0', 'on': '#0A0A0A',
             'url': '/atencion/', 'descripcion': 'Quejas, dudas, asesoría, mapas y urgencias.'},
    'flota': {'app': 'mant_flota', 'nombre': 'Mantenimiento de flota', 'color': '#D2112D', 'on': '#FFFFFF',
             'url': '/flota/', 'descripcion': 'Material rodante: trenes, autobuses, cabinas y bicis.'},
    'infra': {'app': 'mant_infraestructura', 'nombre': 'Mantenimiento de infraestructura', 'color': '#7CB82F', 'on': '#0A0A0A',
             'url': '/infraestructura/', 'descripcion': 'Instalaciones fijas, vías, fechas, costos y personal.'},
    'ingenieria': {'app': 'ingenieria_proyectos', 'nombre': 'Ingeniería y proyectos', 'color': '#8A3F96', 'on': '#FFFFFF',
             'url': '/ingenieria/', 'descripcion': 'Nuevas líneas, preventivos, reestructuraciones y ahorros.'},
    'rh': {'app': 'recursos_humanos', 'nombre': 'Recursos humanos', 'color': '#E8559F', 'on': '#0A0A0A',
             'url': '/rh/', 'descripcion': 'Contratación, pagos, nóminas, desempeño y clima.'},
    'seguridad': {'app': 'seguridad_juridico', 'nombre': 'Seguridad y jurídico', 'color': '#0A0A0A', 'on': '#FFFFFF',
             'url': '/seguridad/', 'descripcion': 'Personal de seguridad por niveles y casos legales.'},
}

ROLES = [(k, v['nombre']) for k, v in DEPARTAMENTOS.items()]
