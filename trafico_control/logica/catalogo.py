"""
Catálogo de la red de movilidad de la CDMX.

Cómo se escriben las paradas de cada línea:
  * ("Nombre", lat, lon)  -> coordenada explícita (ancla).
  * "Nombre"              -> se interpola entre las anclas vecinas de la misma línea.
  * "Nombre@Otra"         -> toma las coordenadas de otra estación ya definida (transbordo).

Las estaciones de Metro, Tren Ligero y Cablebús L1/L2 usan las coordenadas que ya tenía el
proyecto. Las de Metrobús, RTP y las nuevas cicloestaciones son APROXIMADAS: los nombres y el
orden vienen de listados públicos, pero las posiciones se interpolan sobre cada corredor.
Para afinarlas, reemplaza las anclas por las coordenadas oficiales (capas del SIEG / datos.cdmx).
"""
import unicodedata

from .catalogo_metro import METRO

# --------------------------------------------------------------------------- colores
COLORES = {
    "METRO": {
        "1": "#F04E98", "2": "#005EB8", "3": "#AF9800", "4": "#6EC1E4", "5": "#FFD100", "6": "#DA291C",
        "7": "#FF671F", "8": "#009A44", "9": "#5C2C16", "A": "#9E2A8E", "B": "#6E7F77", "12": "#C99A00",
    },
    "MB": {
        "1": "#D91E2A", "2": "#8E24AA", "3": "#4E6E2E", "4": "#F57C00", "5": "#039BE5", "6": "#C2185B",
        "7": "#2E7D32",
    },
    "CBB": {"1": "#0077C8", "2": "#7B1FA2"},
    "TL": {"1": "#0D47A1"},
}
COLOR_RTP = "#0D9488"
COLOR_ECOBICI = "#E11D48"


def normalizar(nombre):
    """Nombre base comparable entre sistemas: sin acentos, sin paréntesis ni sufijos tras '/'."""
    base = nombre.split("(")[0].split("/")[0].strip().lower()
    base = unicodedata.normalize("NFD", base)
    return "".join(c for c in base if unicodedata.category(c) != "Mn")


def _clave_linea(nombre):
    # "Línea 12 (Dorada)" -> "12", "Línea A (Morado)" -> "A"
    partes = nombre.split()
    return partes[1] if len(partes) > 1 and partes[0].lower().startswith("l") else ""


_REGISTRO = {}  # nombre normalizado -> (lat, lon)  (gana la primera definición)


def _resolver(paradas, nombre_linea):
    """Convierte la especificación de paradas en [(nombre, lat, lon)] con todas las coordenadas."""
    items = []
    for p in paradas:
        if isinstance(p, str):
            if "@" in p:
                nombre, ref = [x.strip() for x in p.split("@", 1)]
                clave = normalizar(ref)
                if clave not in _REGISTRO:
                    raise KeyError(f"{nombre_linea}: la referencia @{ref} no existe todavía")
                items.append([nombre, *_REGISTRO[clave]])
            else:
                items.append([p, None, None])
        else:
            items.append([p[0], p[1], p[2]])

    anclas = [i for i, it in enumerate(items) if it[1] is not None]
    if not anclas or anclas[0] != 0 or anclas[-1] != len(items) - 1:
        raise ValueError(f"{nombre_linea}: la primera y la última parada necesitan coordenadas")
    for a, b in zip(anclas, anclas[1:]):
        for k in range(a + 1, b):
            t = (k - a) / (b - a)
            items[k][1] = round(items[a][1] + (items[b][1] - items[a][1]) * t, 5)
            items[k][2] = round(items[a][2] + (items[b][2] - items[a][2]) * t, 5)
    for nombre, lat, lon in items:
        _REGISTRO.setdefault(normalizar(nombre), (lat, lon))
    return [tuple(it) for it in items]


# --------------------------------------------------------------------------- definiciones
def _tramo(medio, linea, color, direccion, corredor, apertura, cierre, paradas, nota=""):
    return dict(
        medio=medio, linea=linea, color=color, direccion=direccion, corredor=corredor,
        apertura=apertura, cierre=cierre, paradas=_resolver(paradas, f"{medio} {linea}"), nota=nota,
    )


def construir():
    _REGISTRO.clear()
    L = []

    # ---- METRO (coordenadas del proyecto original)
    for m in METRO:
        L.append(_tramo(
            "METRO", m["linea"], COLORES["METRO"][_clave_linea(m["linea"])], m["direccion"], m["corredor"],
            m["apertura"], m["cierre"], m["paradas"],
        ))

    mb = lambda clave: COLORES["MB"][clave]
    h_mb = ((4, 30), (0, 0))

    # ---- METROBÚS L1 (Insurgentes) — 46 estaciones
    L.append(_tramo(
        "MB", "Línea 1 (Rojo)", mb("1"), "Indios Verdes <-> El Caminero", "Corredor Insurgentes", *h_mb,
        [
            "Indios Verdes@Indios Verdes", "Deportivo 18 de Marzo@Deportivo 18 de Marzo", "Euzkaro", "Potrero@Potrero",
            "La Raza@La Raza", "Circuito", "San Simón", "Manuel González", "Buenavista@Buenavista", "El Chopo",
            "Revolución", "Plaza de la República", ("Reforma", 19.4326, -99.1578), "Hamburgo",
            ("Glorieta de los Insurgentes", 19.4237, -99.1631), "Durango", "Álvaro Obregón", "Sonora", "Campeche",
            "Chilpancingo@Chilpancingo", ("Nuevo León", 19.4018, -99.1705), "La Piedad",
            ("Poliforum", 19.3915, -99.1732), "Nápoles", "Colonia del Valle", "Ciudad de los Deportes",
            "Parque Hundido", ("Félix Cuevas", 19.3752, -99.1763), ("Río Churubusco", 19.3656, -99.1795),
            "Teatro Insurgentes", "José María Velasco", "Francia", "Olivo", "Altavista", "La Bombilla",
            ("Dr. Gálvez", 19.3474, -99.1892), ("Ciudad Universitaria", 19.3324, -99.1905),
            "Centro Cultural Universitario", ("Perisur", 19.3048, -99.1902), "Villa Olímpica", "Corregidora",
            "Ayuntamiento", "Fuentes Brotantes", "Santa Úrsula", "La Joya", ("El Caminero", 19.2775, -99.1755),
        ],
    ))

    # ---- METROBÚS L2 (Eje 4 Sur) — 34 estaciones
    L.append(_tramo(
        "MB", "Línea 2 (Morado)", mb("2"), "Tacubaya <-> Tepalcates", "Eje 4 Sur", *h_mb,
        [
            "Tacubaya@Tacubaya", "Antonio Maceo", "Parque Lira", "De La Salle", "Patriotismo@Patriotismo", "Escandón",
            "Nuevo León@Nuevo León", "Viaducto", "Amores", "Etiopía/Plaza de la Transparencia@Etiopía", "Centro SCOP",
            "Xola@Xola", "Las Américas", "Andrés Molina", "La Viga", "Coyuya", "Metro Coyuya", "Canela", "Tlacotal",
            "Goma", "Iztacalco", "UPIICSA", "El Rodeo", "Río Tecolutla", "Río Mayo", "Rojo Gómez", "Río Frío",
            "Del Moral", "Leyes de Reforma", "CCH Oriente", "Constitución de Apatzingán",
            "Canal de San Juan@Canal de San Juan", "Nicolás Bravo", "Tepalcates@Tepalcates",
        ],
    ))

    # ---- METROBÚS L3 (Eje 1 Poniente) — 38 estaciones
    L.append(_tramo(
        "MB", "Línea 3 (Verde Olivo)", mb("3"), "Tenayuca <-> Pueblo Santa Cruz Atoyac", "Eje 1 Poniente / Cuauhtémoc",
        *h_mb,
        [
            ("Tenayuca", 19.5325, -99.1725), "San José de la Escalera", "Progreso Nacional", "Tres Anegas", "Júpiter",
            "La Patera", "Poniente 146", ("Montevideo", 19.4945, -99.1485), "Poniente 134", "Poniente 128",
            "Magdalena de las Salinas", "Coltongo", "Cuitláhuac", "Héroe de Nacozari", "Hospital La Raza",
            "La Raza@La Raza", "Circuito", "Tolnáhuac", "Tlatelolco@Tlatelolco", "Ricardo Flores Magón",
            "Guerrero@Guerrero", "Buenavista", "Mina", "Hidalgo@Hidalgo", "Juárez@Juárez", "Balderas@Balderas",
            "Cuauhtémoc", "Jardín Pushkin", "Hospital General@Hospital General", "Dr. Márquez",
            "Centro Médico@Centro Médico", "Obrero Mundial", "Etiopía/Plaza de la Transparencia@Etiopía", "Luz Saviñón",
            "Eugenia@Eugenia", "División del Norte@División del Norte", "Miguel Laurent",
            ("Pueblo Santa Cruz Atoyac", 19.3652, -99.1592),
        ],
    ))

    # ---- METROBÚS L4 — ruta Aeropuerto / Pantitlán (20) y ruta Centro Histórico
    L.append(_tramo(
        "MB", "Línea 4 (Naranja) Buenavista - Aeropuerto", mb("4"), "Buenavista <-> Aeropuerto T1/T2 / Pantitlán",
        "Centro Histórico / San Lázaro / AICM", *h_mb,
        [
            "Buenavista@Buenavista", "Alcaldía Cuauhtémoc", "México Tenochtitlan", "Museo San Carlos", "Hidalgo@Hidalgo",
            "Bellas Artes@Bellas Artes", "Teatro Blanquita", "República de Chile", "República de Argentina",
            "Mercado Abelardo L. Rodríguez", "Mixcalco", "Ferrocarril de Cintura", "Mercado Morelos",
            "Archivo General de la Nación", "San Lázaro@San Lázaro", ("Terminal 1", 19.4364, -99.0720),
            ("Terminal 2", 19.4120, -99.0790), "Pantitlán@Pantitlán", ("Calle 6", 19.4005, -99.0595),
            ("Alameda Oriente", 19.3950, -99.0530),
        ],
    ))

    # ---- METROBÚS L7 (Reforma) — 31 estaciones (se define antes de la ruta Centro de L4 por la referencia a Amajac)
    L.append(_tramo(
        "MB", "Línea 7 (Verde)", mb("7"), "Campo Marte <-> Indios Verdes", "Paseo de la Reforma / Calz. de los Misterios",
        *h_mb,
        [
            ("Campo Marte", 19.4254, -99.2037), "Auditorio@Auditorio", "Antropología", "Gandhi",
            "Chapultepec@Chapultepec", "La Diana", ("El Ángel", 19.4270, -99.1677), "El Ahuehuete", "Hamburgo@Hamburgo",
            "Reforma@Reforma", "París", "Amajac", "El Caballito", "Hidalgo@Hidalgo", "Glorieta Violeta",
            "Garibaldi Mercado Lagunilla@Garibaldi", "Glorieta Cuitláhuac", "Tres Culturas", "Peralvillo",
            "Mercado Beethoven", "Misterios@Misterios", "Clave", "Robles Domínguez", "Excélsior", "Necaxa",
            "Avenida Talismán", "Garrido", "Delegación Gustavo A. Madero", "Hospital Infantil La Villa",
            "De los Misterios", "Indios Verdes@Indios Verdes",
        ],
    ))

    L.append(_tramo(
        "MB", "Línea 4 (Naranja) Ruta Centro Histórico", mb("4"), "México Tenochtitlan <-> San Lázaro",
        "Centro Histórico / Merced", *h_mb,
        [
            "México Tenochtitlan@México Tenochtitlan", "Plaza de la República@Plaza de la República", "Amajac@Amajac",
            "Defensoría Pública", "Vocacional 5", "Juárez@Juárez", "Mercado San Juan", "Eje Central", "El Salvador",
            "Isabel la Católica@Isabel la Católica", "Museo de la Ciudad", "Pino Suárez@Pino Suárez", "Las Cruces",
            "La Merced@Merced", "Mercado de Sonora", "Cecilio Robelo", "Eduardo Molina Centro", "Moctezuma@Moctezuma",
            "San Lázaro@San Lázaro",
        ],
    ))

    # ---- METROBÚS L5 (Eje 3 Oriente / Canal) — 50 estaciones
    L.append(_tramo(
        "MB", "Línea 5 (Azul)", mb("5"), "Río de los Remedios <-> Preparatoria 1", "Eje 3 Oriente / Av. del Taller / Canal",
        *h_mb,
        [
            "Río de los Remedios@Río de los Remedios", "5 de Mayo", "Vasco de Quiroga", "El Coyol", "Preparatoria 3",
            "San Juan de Aragón", "Río de Guadalupe", "Talismán@Talismán", "Victoria", "Oriente 101", "Río Santa Coleta",
            "Río Consulado", "Canal del Norte@Canal del Norte", "Deportivo Eduardo Molina", "Mercado Morelos@Morelos",
            "Archivo General de la Nación", "San Lázaro@San Lázaro", "Moctezuma@Moctezuma", "Venustiano Carranza",
            "Avenida del Taller", "Mixiuhca@Mixiuhca", "Hospital General Troncoso", "Metro Coyuya@Coyuya", "Recreo",
            "Oriente 116", "Colegio de Bachilleres 3", "Canal de Apatlaco", "Apatlaco@Apatlaco", "Aculco@Aculco",
            "Churubusco Oriente", "Escuadrón 201@Escuadrón 201", "Atanasio G. Sarabia", "Ermita Iztapalapa", "Ganaderos",
            "Pueblo Los Reyes", "Barrio San Antonio", "Calzada Taxqueña", "Cafetales", "ESIME Culhuacán@Culhuacán",
            "Manuela Sáenz", "La Virgen", "Tepetlapa", "Las Bombas", "Vista Hermosa", "Calzada del Hueso", "Cañaverales",
            "Muyuguarda", "Circuito Cuemanco", "DIF Xochimilco", ("Preparatoria 1", 19.2780, -99.1000),
        ],
    ))

    # ---- METROBÚS L6 (Eje 5 Norte) — 37 estaciones
    L.append(_tramo(
        "MB", "Línea 6 (Rosa)", mb("6"), "El Rosario <-> Villa de Aragón", "Eje 5 Norte", *h_mb,
        [
            "El Rosario@El Rosario", "Colegio de Bachilleres 1", "De las Culturas", "Ferrocarriles Nacionales",
            "UAM Azcapotzalco@UAM-Azcapotzalco", "Tecnoparque", "Norte 59", "Norte 45@Norte 45", "Montevideo@Montevideo",
            "Lindavista-Vallejo", "Instituto del Petróleo@Instituto del Petróleo", "San Bartolo",
            "Instituto Politécnico Nacional", "Riobamba", "Deportivo 18 de Marzo@Deportivo 18 de Marzo", "La Villa",
            "De los Misterios@De los Misterios", "Hospital Infantil La Villa@Hospital Infantil La Villa",
            "Delegación Gustavo A. Madero@Delegación Gustavo A. Madero", "Martín Carrera@Martín Carrera",
            "Hospital General La Villa", "San Juan de Aragón", "Gran Canal", "Casas Alemán", "Pueblo San Juan de Aragón",
            "Loreto Fabela", "482", "414", "416 Oriente", "416 Poniente", "Deportivo Los Galeana", "Ampliación Providencia",
            "Volcán de Fuego", "La Pradera", "Colegio de Bachilleres 9", "Francisco Morazán",
            "Villa de Aragón@Villa de Aragón",
        ],
    ))

    # ---- CABLEBÚS L1 y L2 (coordenadas del proyecto)
    L.append(_tramo(
        "CBB", "Línea 1 (Azul / Cian)", COLORES["CBB"]["1"], "Indios Verdes <-> Cuautepec / Tlalpexco",
        "Corredor Sierra de Guadalupe", (5, 0), (23, 0),
        [("Indios Verdes", 19.4959, -99.1202), ("Santa María Ticomán", 19.5146, -99.1319),
         ("La Pastora", 19.5276, -99.1387), ("Campos Revolución", 19.5432, -99.1412),
         ("Cuautepec", 19.5525, -99.1368), ("Tlalpexco", 19.5535, -99.1275)],
    ))
    L.append(_tramo(
        "CBB", "Línea 2 (Morado)", COLORES["CBB"]["2"], "Constitución de 1917 <-> Santa Marta",
        "Corredor Sierra de Santa Catarina", (5, 0), (23, 0),
        [("Constitución de 1917", 19.3461, -99.0647), ("Quetzalcóatl", 19.3442, -99.0545),
         ("Las Torres Buenavista", 19.3435, -99.0442), ("Xalpa", 19.3452, -99.0325),
         ("Lomas de la Estancia", 19.3518, -99.0235), ("San Miguel Teotongo", 19.3568, -99.0182),
         ("Santa Marta", 19.3602, -99.0148)],
    ))

    # ---- TREN LIGERO — 18 estaciones
    L.append(_tramo(
        "TL", "Línea 1 (Azul)", COLORES["TL"]["1"], "Tasqueña <-> Xochimilco", "Calzada de Tlalpan", (5, 0), (23, 30),
        [
            ("Tasqueña", 19.3438, -99.1404), ("Las Torres", 19.3385, -99.1415), ("Ciudad Jardín", 19.3342, -99.1422),
            ("La Virgen", 19.3298, -99.1429), ("Xotepingo", 19.3254, -99.1435), ("Nezahualpilli", 19.3208, -99.1440),
            ("Registro Federal", 19.3155, -99.1445), ("Textitlán", 19.3105, -99.1448), "El Vergel",
            ("Estadio Azteca", 19.3029, -99.1452), ("Huipulco", 19.2958, -99.1442), "Xomali", "Periférico",
            ("La Noria", 19.2865, -99.1365), "Huichapan", ("Tepepan", 19.2775, -99.1292), "Francisco Goitia",
            ("Xochimilco", 19.2577, -99.1038),
        ],
    ))

    # ---- RTP: corredores de autobús que complementan o sustituyen a las líneas de Metro (representativos)
    h_rtp = ((5, 0), (23, 0))
    rtp = [
        ("Corredor RTP 1 (Cuatro Caminos - Observatorio)", "Cuatro Caminos <-> Observatorio", "Periférico Poniente / Polanco",
         ["Cuatro Caminos@Cuatro Caminos", "Tacuba@Tacuba", "San Joaquín@San Joaquín", "Polanco@Polanco",
          "Auditorio@Auditorio", "Constituyentes@Constituyentes", "Observatorio@Observatorio"]),
        ("Corredor RTP 2 (Tasqueña - Ciudad Universitaria)", "Tasqueña <-> Universidad", "Av. Miguel Ángel de Quevedo",
         ["Tasqueña@Tasqueña", "Viveros@Viveros", "Miguel Ángel de Quevedo@Miguel Ángel de Quevedo", "Copilco@Copilco",
          "Universidad@Universidad"]),
        ("Corredor RTP 3 (Pantitlán - La Paz)", "Pantitlán <-> La Paz", "Calzada Ignacio Zaragoza (paralelo a Línea A)",
         ["Pantitlán@Pantitlán", "Agrícola Oriental@Agrícola Oriental", "Peñón Viejo@Peñón Viejo", "Acatitla@Acatitla",
          "Santa Marta@Santa Marta", "Los Reyes@Los Reyes", "La Paz@La Paz"]),
        ("Corredor RTP 4 (Atlalilco - Tláhuac)", "Atlalilco <-> Tláhuac", "Av. Tláhuac (paralelo a Línea 12)",
         ["Atlalilco@Atlalilco", "Culhuacán@Culhuacán", "San Andrés Tomatlán@San Andrés Tomatlán",
          "Periférico Oriente@Periférico Oriente", "Tezonco@Tezonco", "Olivos@Olivos", "Zapotitlán@Zapotitlán",
          "Tláhuac@Tláhuac"]),
        ("Corredor RTP 5 (Indios Verdes - Pantitlán)", "Indios Verdes <-> Pantitlán", "Eje Norte-Oriente",
         ["Indios Verdes@Indios Verdes", "Deportivo 18 de Marzo@Deportivo 18 de Marzo", "Martín Carrera@Martín Carrera",
          "Oceanía@Oceanía", "Terminal Aérea@Terminal Aérea", "Pantitlán@Pantitlán"]),
        ("Corredor RTP 6 (Chapultepec - San Lázaro)", "Chapultepec <-> San Lázaro", "Av. Chapultepec / Fray Servando (paralelo a Línea 1)",
         ["Chapultepec@Chapultepec", "Insurgentes@Insurgentes", "Cuauhtémoc@Cuauhtémoc", "Balderas@Balderas",
          "Salto del Agua@Salto del Agua", "Pino Suárez@Pino Suárez", "Merced@Merced", "San Lázaro@San Lázaro"]),
        ("Corredor RTP 7 (Tacubaya - Barranca del Muerto)", "Tacubaya <-> Barranca del Muerto", "Av. Revolución",
         ["Tacubaya@Tacubaya", "San Pedro de los Pinos@San Pedro de los Pinos", "San Antonio@San Antonio",
          "Mixcoac@Mixcoac", "Barranca del Muerto@Barranca del Muerto"]),
    ]
    for nombre, direccion, corredor, paradas in rtp:
        L.append(_tramo("RTP", nombre, COLOR_RTP, direccion, corredor, *h_rtp, paradas,
                        nota="Ruta representativa: ajusta nombres/trazo con el catálogo oficial de RTP."))

    # ---- ECOBICI: polígonos de cicloestaciones
    h_eco = ((5, 0), (0, 30))
    eco = [
        ("Centro Cicloestaciones Reforma - Juárez", "Paseo de la Reforma y Juárez", "Polígono Reforma / Juárez", [
            ("CE-001 Ángel de la Independencia", 19.4270, -99.1677), ("CE-007 Hamburgo / Florencia", 19.4258, -99.1642),
            ("CE-014 Glorieta Colón", 19.4334, -99.1559), ("CE-021 Bucareli / Morelos", 19.4310, -99.1494),
            ("CE-029 Alameda Central", 19.4359, -99.1445)]),
        ("Centro Cicloestaciones Roma - Condesa - Polanco", "Roma Norte, Condesa y Polanco", "Polígono Roma / Condesa / Polanco", [
            ("CE-084 Álvaro Obregón / Córdoba", 19.4189, -99.1618), ("CE-102 Parque México", 19.4117, -99.1707),
            ("CE-145 Mazaryk / Schiller", 19.4325, -99.1885), ("CE-162 Parque Lincoln", 19.4319, -99.1948)]),
        ("Centro Cicloestaciones Centro Histórico", "Zócalo, Bellas Artes y Garibaldi", "Polígono Centro Histórico", [
            ("Cicloestación Zócalo", 19.4326, -99.1332), ("Cicloestación Madero / Isabel la Católica", 19.4330, -99.1380),
            ("Cicloestación Palacio de Bellas Artes", 19.4352, -99.1412), ("Cicloestación Mercado San Juan", 19.4330, -99.1440),
            ("Cicloestación Plaza Garibaldi", 19.4430, -99.1395), ("Cicloestación La Ciudadela", 19.4285, -99.1450)]),
        ("Centro Cicloestaciones Chapultepec - Polanco", "Bosque de Chapultepec y Polanco", "Polígono Chapultepec / Polanco", [
            ("Cicloestación Campo Marte", 19.4254, -99.2037), ("Cicloestación Auditorio Nacional", 19.4255, -99.1925),
            ("Cicloestación Museo de Antropología", 19.4260, -99.1860), ("Cicloestación Presidente Masaryk", 19.4330, -99.1950),
            ("Cicloestación Museo Soumaya", 19.4408, -99.2050)]),
        ("Centro Cicloestaciones Coyoacán - Copilco", "Coyoacán, Viveros y Ciudad Universitaria", "Polígono Coyoacán / Copilco", [
            ("Cicloestación Jardín Centenario", 19.3499, -99.1619), ("Cicloestación Viveros de Coyoacán", 19.3541, -99.1725),
            ("Cicloestación Metro Coyoacán", 19.3614, -99.1704), ("Cicloestación Metro Copilco", 19.3358, -99.1765),
            ("Cicloestación Metro Universidad", 19.3251, -99.1743)]),
        ("Centro Cicloestaciones Del Valle - Nápoles", "Colonia del Valle y Nápoles", "Polígono Del Valle / Nápoles", [
            ("Cicloestación World Trade Center", 19.3955, -99.1745), ("Cicloestación Parque Hundido", 19.3830, -99.1780),
            ("Cicloestación Plaza de Toros", 19.3840, -99.1810), ("Cicloestación Insurgentes Sur / Mercaderes", 19.3770, -99.1767)]),
        ("Centro Cicloestaciones Santa María - Buenavista", "Santa María la Ribera y Buenavista", "Polígono Santa María / Buenavista", [
            ("Cicloestación Kiosco Morisco", 19.4440, -99.1580), ("Cicloestación Museo del Chopo", 19.4400, -99.1560),
            ("Cicloestación Buenavista", 19.4487, -99.1536)]),
    ]
    for nombre, direccion, corredor, paradas in eco:
        L.append(_tramo("ECOBICI", nombre, COLOR_ECOBICI, direccion, corredor, *h_eco, paradas))

    return L


if __name__ == "__main__":  # pragma: no cover
    total = 0
    for t in construir():
        print(f"{t['medio']:8} {t['linea'][:55]:55} {len(t['paradas']):3} paradas")
        total += len(t["paradas"])
    print("TOTAL", total)
