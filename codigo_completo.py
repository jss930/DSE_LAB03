import pandas as pd
import numpy as np
import csv
import re

from sqlalchemy import create_engine, text

PRODUCTS_FILE = 'products.txt'
CATALOG_FILE = 'Catalog_Orders.txt'
WEB_FILE = 'Web_orders.txt'

DB_USER = 'postgres'
DB_PASSWORD = 'tu_password'
DB_HOST = 'localhost'
DB_PORT = '5432'
DB_NAME = 'dw'

DATABASE_URL = (
    f'postgresql://{DB_USER}:{DB_PASSWORD}'
    f'@{DB_HOST}:{DB_PORT}/{DB_NAME}'
)

# =========================================================
# 1. EXTRACT
# =========================================================

print("=" * 70)
print("1. EXTRACCIÓN DE DATOS")
print("=" * 70)

# =========================================================
# LEER PRODUCTS
# =========================================================

products = pd.read_csv(
    PRODUCTS_FILE,
    sep=',',
    quotechar='"',
    encoding='utf-8'
)

print("\n=== PRODUCTS ===")
print(products.head())
print(f"Shape: {products.shape}")

# =========================================================
# LEER CATALOG_ORDERS
# =========================================================

catalog = pd.read_csv(
    CATALOG_FILE,
    sep=',',
    quotechar='"',
    encoding='utf-8'
)

print("\n=== CATALOG ORDERS ===")
print(catalog.head())
print(f"Shape: {catalog.shape}")

# =========================================================
# LEER WEB_ORDERS
# =========================================================
# La cabecera usa comas
# Los datos usan ;
# Por eso se necesita lectura manual

with open(WEB_FILE, 'r', encoding='utf-8') as f:
    lineas = f.readlines()

# Cabecera
header = [
    col.strip().strip('"')
    for col in lineas[0].strip().split(',')
]

# Datos
datos = []

for linea in lineas[1:]:

    linea = linea.strip()

    if not linea:
        continue

    lector = csv.reader(
        [linea],
        delimiter=';',
        quotechar='"'
    )

    fila = next(lector)

    fila = [
        campo.strip().strip('"')
        for campo in fila
    ]

    datos.append(fila)

web = pd.DataFrame(datos, columns=header)

# =========================================================
# CONVERTIR TIPOS
# =========================================================

web['INV'] = pd.to_numeric(
    web['INV'],
    errors='coerce'
)

web['QTY'] = pd.to_numeric(
    web['QTY'],
    errors='coerce'
)

web['custnum'] = web['custnum'].astype(str)

print("\n=== WEB ORDERS ===")
print(web.head())
print(f"Shape: {web.shape}")

# =========================================================
# NORMALIZAR NOMBRES DE COLUMNAS
# =========================================================

catalog.rename(
    columns={'custnum': 'CustomerID'},
    inplace=True
)

web.rename(
    columns={'custnum': 'CustomerID'},
    inplace=True
)

catalog['QTY'] = pd.to_numeric(
    catalog['QTY'],
    errors='coerce'
)

# =========================================================
# 2. EXPLORACIÓN
# =========================================================

print("\n" + "=" * 70)
print("2. EXPLORACIÓN Y PROFILING")
print("=" * 70)

# =========================================================
# VALORES NULOS
# =========================================================

print("\n=== VALORES NULOS ===")

print("\nCatalog:")
print(catalog.isnull().sum())

print("\nWeb:")
print(web.isnull().sum())

print("\nProducts:")
print(products.isnull().sum())

# =========================================================
# VALIDACIÓN DE CATALOG
# =========================================================

catalogos_validos = set(
    products['TYPE']
    .astype(str)
    .str.strip()
)

catalog['CATALOG_clean'] = (
    catalog['CATALOG']
    .astype(str)
    .str.strip()
)

web['CATALOG_clean'] = (
    web['CATALOG']
    .astype(str)
    .str.strip()
)

catalog_invalidos = (
    set(catalog['CATALOG_clean'].unique())
    - catalogos_validos
)

web_invalidos = (
    set(web['CATALOG_clean'].unique())
    - catalogos_validos
)

print("\n=== CATALOG INVÁLIDOS ===")

print("\nCatalog:")
print(catalog_invalidos)

print("\nWeb:")
print(web_invalidos)

# =========================================================
# VALIDACIÓN DE PCODE
# =========================================================

print("\n=== VALIDACIÓN PCODE ===")

pcode_patron = r'^[A-Za-z]+\d+$'

catalog['PCODE_clean'] = (
    catalog['PCODE']
    .astype(str)
    .str.strip()
    .str.upper()
)

web['PCODE_clean'] = (
    web['PCODE']
    .astype(str)
    .str.strip()
    .str.upper()
)

catalog_pcode_valido = (
    catalog['PCODE_clean']
    .str.match(pcode_patron, na=False)
    .all()
)

web_pcode_valido = (
    web['PCODE_clean']
    .str.match(pcode_patron, na=False)
    .all()
)

print(f"\nCatalog válido: {catalog_pcode_valido}")
print(f"Web válido: {web_pcode_valido}")

# =========================================================
# TOP CLIENTES
# =========================================================

top_clientes_catalog = (
    catalog.groupby('CustomerID')['QTY']
    .sum()
    .nlargest(5)
)

top_clientes_web = (
    web.groupby('CustomerID')['QTY']
    .sum()
    .nlargest(5)
)

print("\n=== TOP CLIENTES CATALOG ===")
print(top_clientes_catalog)

print("\n=== TOP CLIENTES WEB ===")
print(top_clientes_web)

# =========================================================
# FUNCIÓN LIMPIEZA FECHAS
# =========================================================

def convertir_fecha_catalog(fecha_str):

    if pd.isna(fecha_str):
        return pd.NaT

    partes = re.findall(r'\d+', str(fecha_str))

    try:

        if len(partes) >= 3:

            dia = int(partes[0])

            if int(partes[1]) > 12:

                anio = int(partes[1])
                mes = int(partes[2])

            else:

                mes = int(partes[1])
                anio = int(partes[2])

            if anio < 100:
                anio += 1900

            return pd.Timestamp(
                year=anio,
                month=mes,
                day=dia
            )

    except:
        return pd.NaT

    return pd.NaT

# =========================================================
# FUNCIÓN LIMPIEZA CATALOG
# =========================================================

def limpiar_catalog(valor):

    if pd.isna(valor):
        return np.nan

    valor = (
        str(valor)
        .strip()
        .title()
    )

    reemplazos = {

        # SOFTWARE
        'Softwars': 'Software',
        'Softwares': 'Software',
        'Softwar': 'Software',

        # SPORTS
        'Sport': 'Sports',
        'Sporst': 'Sports',
        'Spots': 'Sports',

        # GARDENING
        'Gardning': 'Gardening',
        'Gardenings': 'Gardening',
        'Gardnng': 'Gardening',
        'Gardeningg': 'Gardening',
        'GARDENING': 'Gardening',

        # PETS
        'Pet': 'Pets',
        'Pest': 'Pets',
        'Prts': 'Pets',
        'Pats': 'Pets',

        # TOYS
        'Toy': 'Toys',
        'Tosy': 'Toys',
        'Tots': 'Toys',
        ',Ty4400': 'Toys',

        # COLLECTIBLES
        'Collectible': 'Collectibles',
        'Collectables': 'Collectibles',
        'Collectable': 'Collectibles',
        'Colectibles': 'Collectibles'
    }

    return reemplazos.get(valor, valor)

# =========================================================
# 3. TRANSFORMACIÓN ETL
# =========================================================

print("\n" + "=" * 70)
print("3. TRANSFORMACIÓN ETL")
print("=" * 70)

# =========================================================
# LIMPIAR QTY
# =========================================================

catalog['QTY'] = catalog['QTY'].fillna(1)
web['QTY'] = web['QTY'].fillna(1)

# =========================================================
# CORREGIR PCODE
# =========================================================

catalog['PCODE_clean'] = (
    catalog['PCODE_clean']
    .str.replace('O', '0')
)

web['PCODE_clean'] = (
    web['PCODE_clean']
    .str.replace('O', '0')
)

# =========================================================
# CORREGIR COLUMNAS DESPLAZADAS EN WEB
# =========================================================

print("\nCorrigiendo columnas desplazadas...")

web_corrected = web.copy()

web_corrected['PCODE'] = web['DATE']
web_corrected['DATE'] = web['CATALOG']
web_corrected['CATALOG'] = web['PCODE']

# =========================================================
# LIMPIAR CATALOG
# =========================================================

catalog['CATALOG'] = (
    catalog['CATALOG']
    .apply(limpiar_catalog)
)

web_corrected['CATALOG'] = (
    web_corrected['CATALOG']
    .apply(limpiar_catalog)
)

# =========================================================
# LIMPIAR FECHAS
# =========================================================

catalog['DATE_dt'] = (
    catalog['DATE']
    .apply(convertir_fecha_catalog)
)

web_corrected['DATE_dt'] = pd.to_datetime(
    web_corrected['DATE'],
    format='%d/%m/%Y %H:%M:%S',
    errors='coerce'
)

# =========================================================
# CREAR COLUMNA CHANNEL
# =========================================================

catalog['CHANNEL'] = 'Catalog'
web_corrected['CHANNEL'] = 'Web'

# =========================================================
# INTEGRAR DATASETS
# =========================================================

fact_table = pd.concat(
    [catalog, web_corrected],
    ignore_index=True
)

print(f"\nFilas integradas: {fact_table.shape[0]}")

# =========================================================
# 4. EXPORTAR CSV LIMPIOS
# =========================================================

print("\n" + "=" * 70)
print("4. EXPORTANDO CSV LIMPIOS")
print("=" * 70)

# =========================================================
# PRODUCTS CLEAN
# =========================================================

products_clean = products.copy()

products_clean.columns = (
    products_clean.columns
    .str.strip()
    .str.upper()
)

products_clean.rename(
    columns={'TYPE': 'CATEGORY'},
    inplace=True
)

products_clean.to_csv(
    'products_clean.csv',
    index=False,
    encoding='utf-8'
)

print("products_clean.csv generado")

# =========================================================
# CATALOG CLEAN
# =========================================================

catalog_clean = catalog.copy()

catalog_clean['PCODE'] = (
    catalog_clean['PCODE']
    .astype(str)
    .str.upper()
    .str.strip()
    .str.replace('O', '0')
)

catalog_clean['QTY'] = pd.to_numeric(
    catalog_clean['QTY'],
    errors='coerce'
)

catalog_clean['QTY'] = (
    catalog_clean['QTY']
    .fillna(1)
)

catalog_clean['DATE'] = (
    catalog_clean['DATE']
    .apply(convertir_fecha_catalog)
)

catalog_clean['DATE'] = (
    pd.to_datetime(catalog_clean['DATE'])
    .dt.strftime('%Y-%m-%d %H:%M:%S')
)

catalog_clean.to_csv(
    'catalog_orders_clean.csv',
    index=False,
    encoding='utf-8'
)

print("catalog_orders_clean.csv generado")

# =========================================================
# WEB CLEAN
# =========================================================

web_clean = web_corrected.copy()

web_clean['PCODE'] = (
    web_clean['PCODE']
    .astype(str)
    .str.upper()
    .str.strip()
    .str.replace('O', '0')
)

web_clean['QTY'] = pd.to_numeric(
    web_clean['QTY'],
    errors='coerce'
)

web_clean['QTY'] = (
    web_clean['QTY']
    .fillna(1)
)

web_clean['DATE'] = pd.to_datetime(
    web_clean['DATE'],
    errors='coerce',
    dayfirst=True
)

web_clean['DATE'] = (
    web_clean['DATE']
    .dt.strftime('%Y-%m-%d %H:%M:%S')
)

web_clean.to_csv(
    'web_orders_clean.csv',
    index=False,
    encoding='utf-8'
)

print("web_orders_clean.csv generado")

# =========================================================
# 5. CREACIÓN DATA WAREHOUSE
# =========================================================

print("\n" + "=" * 70)
print("5. CREACIÓN DATA WAREHOUSE")
print("=" * 70)

# =========================================================
# DIM_PRODUCT
# =========================================================

dim_product = products_clean.copy()

dim_product['PRODUCT_KEY'] = range(
    1,
    len(dim_product) + 1
)

# =========================================================
# DIM_CUSTOMER
# =========================================================

dim_customer = pd.DataFrame({

    'CUSTOMER_ORIGINAL':
        fact_table['CustomerID']
        .astype(str)
        .unique()

})

def tipo_cliente(valor):

    valor = str(valor)

    if valor.isnumeric():
        return 'Corporate'

    return 'Individual'

dim_customer['CUSTOMER_TYPE'] = (
    dim_customer['CUSTOMER_ORIGINAL']
    .apply(tipo_cliente)
)

dim_customer['CUSTOMER_KEY'] = range(
    1,
    len(dim_customer) + 1
)

# =========================================================
# DIM_DATE
# =========================================================

dim_date = pd.DataFrame({

    'FULL_DATE':
        fact_table['DATE_dt']
        .dropna()
        .dt.date
        .unique()

})

dim_date['FULL_DATE'] = pd.to_datetime(
    dim_date['FULL_DATE']
)

dim_date['DAY'] = dim_date['FULL_DATE'].dt.day
dim_date['MONTH'] = dim_date['FULL_DATE'].dt.month
dim_date['YEAR'] = dim_date['FULL_DATE'].dt.year

dim_date['DATE_KEY'] = range(
    1,
    len(dim_date) + 1
)

# =========================================================
# DIM_CHANNEL
# =========================================================

dim_channel = pd.DataFrame({

    'CHANNEL_NAME': ['Catalog', 'Web'],
    'CHANNEL_KEY': [1, 2]

})

# =========================================================
# DIM_INVOICE
# =========================================================

dim_invoice = pd.DataFrame({

    'INVOICE_NUMBER':
        fact_table['INV']
        .astype(str)
        .unique()

})

dim_invoice['INVOICE_KEY'] = range(
    1,
    len(dim_invoice) + 1
)

# =========================================================
# CONSTRUIR FACT TABLE
# =========================================================

print("\nConstruyendo FACT_SALES...")

fact_table = fact_table.merge(

    dim_product[
        ['PRODUCT_KEY', 'PCODE', 'PRICE', 'COST']
    ],

    left_on='PCODE_clean',
    right_on='PCODE',
    how='left'
)

fact_table = fact_table.merge(

    dim_customer[
        ['CUSTOMER_KEY', 'CUSTOMER_ORIGINAL']
    ],

    left_on='CustomerID',
    right_on='CUSTOMER_ORIGINAL',
    how='left'
)

fact_table['DATE_ONLY'] = (
    pd.to_datetime(fact_table['DATE_dt'])
    .dt.date
)

dim_date['DATE_ONLY'] = (
    dim_date['FULL_DATE']
    .dt.date
)

fact_table = fact_table.merge(

    dim_date[
        ['DATE_KEY', 'DATE_ONLY']
    ],

    on='DATE_ONLY',
    how='left'
)

fact_table = fact_table.merge(

    dim_channel,

    left_on='CHANNEL',
    right_on='CHANNEL_NAME',
    how='left'
)

fact_table['INV'] = fact_table['INV'].astype(str)

fact_table = fact_table.merge(

    dim_invoice,

    left_on='INV',
    right_on='INVOICE_NUMBER',
    how='left'
)

# =========================================================
# MÉTRICAS
# =========================================================

fact_table['SALES_AMOUNT'] = (
    fact_table['QTY']
    * fact_table['PRICE']
)

fact_table['COST_AMOUNT'] = (
    fact_table['QTY']
    * fact_table['COST']
)

fact_table['PROFIT'] = (
    fact_table['SALES_AMOUNT']
    - fact_table['COST_AMOUNT']
)

# =========================================================
# FACT TABLE FINAL
# =========================================================

fact_sales = fact_table[[
    'DATE_KEY',
    'PRODUCT_KEY',
    'CUSTOMER_KEY',
    'CHANNEL_KEY',
    'INVOICE_KEY',
    'QTY',
    'SALES_AMOUNT',
    'COST_AMOUNT',
    'PROFIT'
]]

# =========================================================
# EXPORTAR DW CSV
# =========================================================

dim_product.to_csv('dim_product.csv', index=False)
dim_customer.to_csv('dim_customer.csv', index=False)
dim_date.to_csv('dim_date.csv', index=False)
dim_channel.to_csv('dim_channel.csv', index=False)
dim_invoice.to_csv('dim_invoice.csv', index=False)
fact_sales.to_csv('fact_sales.csv', index=False)

print("\nCSV del Data Warehouse exportados")

# =========================================================
# 6. LOAD A POSTGRESQL
# =========================================================
""" 
print("\n" + "=" * 70)
print("6. CARGA A POSTGRESQL")
print("=" * 70)

engine = create_engine(DATABASE_URL)

with engine.connect() as conn:

    conn.execute(
        text("CREATE SCHEMA IF NOT EXISTS dw;")
    )

print("\nSchema creado")

# =========================================================
# CARGAR DIMENSIONES
# =========================================================

dim_product.to_sql(
    'dim_product',
    engine,
    schema='dw',
    if_exists='replace',
    index=False
)

dim_customer.to_sql(
    'dim_customer',
    engine,
    schema='dw',
    if_exists='replace',
    index=False
)

dim_date.to_sql(
    'dim_date',
    engine,
    schema='dw',
    if_exists='replace',
    index=False
)

dim_channel.to_sql(
    'dim_channel',
    engine,
    schema='dw',
    if_exists='replace',
    index=False
)

dim_invoice.to_sql(
    'dim_invoice',
    engine,
    schema='dw',
    if_exists='replace',
    index=False
)

fact_sales.to_sql(
    'fact_sales',
    engine,
    schema='dw',
    if_exists='replace',
    index=False
)

print("\nDatos cargados correctamente")
 """
# =========================================================
# VALIDACIÓN FINAL
# =========================================================

print("\n" + "=" * 70)
print("VALIDACIÓN FINAL")
print("=" * 70)

print(f"\nFilas FACT_SALES: {fact_sales.shape[0]}")

print("\nValores nulos:")
print(fact_sales.isnull().sum())

print("\nTop categorías:")
print(
    fact_table['CATALOG']
    .value_counts()
    .head(10)
)

print("\nTop productos:")
print(
    fact_table['PCODE_clean']
    .value_counts()
    .head(10)
)

# =========================================================
# REPORTE FINAL
# =========================================================

with open(
    'reporte_etl.txt',
    'w',
    encoding='utf-8'
) as f:

    f.write("=== REPORTE FINAL ETL ===\n\n")

    f.write(f"Filas FACT_SALES: {fact_sales.shape[0]}\n\n")

    f.write("Top categorías:\n")
    f.write(
        str(
            fact_table['CATALOG']
            .value_counts()
            .head(10)
        )
    )

    f.write("\n\nTop productos:\n")
    f.write(
        str(
            fact_table['PCODE_clean']
            .value_counts()
            .head(10)
        )
    )

print("\nReporte generado")

print("\n" + "=" * 70)
print("PIPELINE ETL COMPLETADO EXITOSAMENTE")
print("=" * 70)