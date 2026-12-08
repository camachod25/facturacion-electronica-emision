# ERD de emisión

Diagrama de las 56 tablas de comprobantes, configuración y catálogos de `db/esquema_emision.sql` (466 columnas,
81 relaciones). El esquema trae además la tabla `logs` (registro de actividad, sin claves foráneas; ver al final). Leyenda: `PK` clave primaria, `FK` clave foránea (`-> tabla` indica a cuál apunta),
`UK` parte de una restricción única, `null` columna opcional. En los diagramas por comprobante las relaciones a
catálogos se indican en la columna (`-> cat_...`) y se dibujan en la sección de catálogos.

Todas las cabeceras (`cab_*`) apuntan a `empresas` por `empresa` y a `establecimientos` por (`empresa`, `estab`).

## Visión general

Las 41 tablas de emisión y cómo se relacionan (sin catálogos ni columnas).

```mermaid
erDiagram
    cab_facturas
    cab_guias_remision
    cab_liquidaciones
    cab_notas_credito
    cab_notas_debito
    cab_retenciones
    destinatarios_guia_remision
    det_destinatarios_guia_rem
    det_facturas
    det_liquidaciones
    det_notas_credito
    detalles_adicionales_destinatarios_guia_rem
    detalles_adicionales_facturas
    detalles_adicionales_liquidaciones
    detalles_adicionales_notas_credito
    docs_sustento_retenciones
    empresas
    establecimientos
    impuestos_detalles_facturas
    impuestos_detalles_liquidaciones
    impuestos_detalles_notas_credito
    impuestos_doc_sustento
    impuestos_notas_debito
    impuestos_reembolsos_doc_sustento
    impuestos_reembolsos_liquidaciones
    info_adicional_facturas
    info_adicional_guias_remision
    info_adicional_liquidaciones
    info_adicional_notas_credito
    info_adicional_notas_debito
    info_adicional_retenciones
    motivos_nota_debito
    pagos_doc_sustento
    pagos_facturas
    pagos_liquidaciones
    pagos_notas_debito
    puntos_emision
    reembolsos_doc_sustento
    reembolsos_liquidaciones
    retenciones_doc_sustento
    retenciones_facturas
    cab_facturas o|--o{ det_facturas : "id_factura"
    cab_facturas ||--o{ info_adicional_facturas : "id_factura"
    cab_facturas ||--o{ pagos_facturas : "id_factura"
    cab_facturas ||--o{ retenciones_facturas : "id_factura"
    cab_guias_remision ||--o{ destinatarios_guia_remision : "id_guia_remision"
    cab_guias_remision ||--o{ info_adicional_guias_remision : "id_guia_remision"
    cab_liquidaciones o|--o{ det_liquidaciones : "id_liquidacion"
    cab_liquidaciones ||--o{ info_adicional_liquidaciones : "id_liquidacion"
    cab_liquidaciones ||--o{ pagos_liquidaciones : "id_liquidacion"
    cab_liquidaciones ||--o{ reembolsos_liquidaciones : "id_liquidacion"
    cab_notas_credito ||--o{ det_notas_credito : "id_nota_credito"
    cab_notas_credito ||--o{ info_adicional_notas_credito : "id_nota_credito"
    cab_notas_debito ||--o{ impuestos_notas_debito : "id_nota_debito"
    cab_notas_debito ||--o{ info_adicional_notas_debito : "id_nota_debito"
    cab_notas_debito ||--o{ motivos_nota_debito : "id_nota_debito"
    cab_notas_debito ||--o{ pagos_notas_debito : "id_nota_debito"
    cab_retenciones ||--o{ docs_sustento_retenciones : "id_retencion"
    cab_retenciones ||--o{ info_adicional_retenciones : "id_retencion"
    destinatarios_guia_remision o|--o{ det_destinatarios_guia_rem : "id_destinatario"
    det_destinatarios_guia_rem ||--o{ detalles_adicionales_destinatarios_guia_rem : "id_detalle"
    det_facturas ||--o{ detalles_adicionales_facturas : "id_detalle"
    det_facturas o|--o{ impuestos_detalles_facturas : "id_detalle"
    det_liquidaciones ||--o{ detalles_adicionales_liquidaciones : "id_detalle"
    det_liquidaciones o|--o{ impuestos_detalles_liquidaciones : "id_detalle"
    det_notas_credito ||--o{ detalles_adicionales_notas_credito : "id_detalle"
    det_notas_credito o|--o{ impuestos_detalles_notas_credito : "id_detalle"
    docs_sustento_retenciones ||--o{ impuestos_doc_sustento : "id_doc_sustento"
    docs_sustento_retenciones ||--o{ pagos_doc_sustento : "id_doc_sustento"
    docs_sustento_retenciones ||--o{ reembolsos_doc_sustento : "id_doc_sustento"
    docs_sustento_retenciones ||--o{ retenciones_doc_sustento : "id_doc_sustento"
    empresas ||--o{ cab_facturas : "empresa"
    empresas ||--o{ cab_guias_remision : "empresa"
    empresas ||--o{ cab_liquidaciones : "empresa"
    empresas ||--o{ cab_notas_credito : "empresa"
    empresas ||--o{ cab_notas_debito : "empresa"
    empresas ||--o{ cab_retenciones : "empresa"
    empresas ||--o{ establecimientos : "id_empresa"
    establecimientos ||--o{ cab_facturas : "empresa,estab"
    establecimientos ||--o{ cab_guias_remision : "empresa,estab"
    establecimientos ||--o{ cab_liquidaciones : "empresa,estab"
    establecimientos ||--o{ cab_notas_credito : "empresa,estab"
    establecimientos ||--o{ cab_notas_debito : "empresa,estab"
    establecimientos ||--o{ cab_retenciones : "empresa,estab"
    establecimientos ||--o{ puntos_emision : "id_establecimiento"
    reembolsos_doc_sustento ||--o{ impuestos_reembolsos_doc_sustento : "id_reembolso_doc_sus"
    reembolsos_liquidaciones ||--o{ impuestos_reembolsos_liquidaciones : "id_reembolso_liq"
```

## Configuración del emisor

Empresa emisora, sus establecimientos y puntos de emisión.

```mermaid
erDiagram
    empresas {
        bigint id PK
        varchar ruc UK
        varchar razon_social
        varchar direccion_matriz
        varchar telefono "null"
        varchar correo "null"
        varchar nombre_comercial "null"
        varchar contribuyente_especial "null"
        varchar obligado_contabilidad "null"
        varchar contribuyente_rimpe "null"
        bigint agente_retencion "null"
        varchar gran_contribuyente "null"
        text firma_elec
        text logo
        varchar regimen "null"
        date firma_vence "null"
    }
    establecimientos {
        bigint id PK
        bigint id_empresa FK,UK "-> empresas"
        varchar establecimiento UK
        text alias
        varchar direccion
        bool activo
    }
    puntos_emision {
        bigint id PK
        bigint id_establecimiento FK,UK "-> establecimientos"
        varchar punto_emision UK
        bigint factura
        bigint nota_deb
        bigint nota_cred
        bigint comp_ret
        bigint liq_com
        bigint guia_rem
        bool activo
        bigint ambiente FK,UK "-> cat_ambientes"
        text info_adicional "null"
    }
    empresas ||--o{ establecimientos : "id_empresa"
    establecimientos ||--o{ puntos_emision : "id_establecimiento"
```

## Factura

Cabecera, detalles con sus impuestos, pagos, retenciones e información adicional.

```mermaid
erDiagram
    cab_facturas {
        bigint id PK
        bigint ambiente FK,UK "-> cat_ambientes"
        bigint tipo_emision FK "-> cat_tipo_emision"
        bigint empresa FK,UK "-> empresas"
        varchar cod_doc FK,UK "-> cat_tipo_comprobantes"
        varchar estab FK,UK "-> establecimientos"
        varchar pto_emi UK
        varchar secuencial UK
        varchar clave_acceso UK
        date fecha_emision
        varchar tipo_id_comprador FK "-> cat_tipo_identificacion"
        varchar razon_social_comprador
        varchar id_comprador
        varchar direccion_comprador "null"
        varchar telefono_comprador "null"
        varchar correo_comprador "null"
        text pk_cliente UK "null"
        double propina
        varchar moneda "null"
        varchar estado_sri
        text mensaje_sri "null"
        timestamp fecha_autorizacion "null"
        varchar estado_consolidacion "null"
        text xml_enviado "null"
        text xml_autorizado "null"
        varchar guia_remision "null"
        timestamp correo_enviado "null"
    }
    det_facturas {
        bigint id PK
        bigint id_factura FK,UK "-> cab_facturas, null"
        varchar codigo_principal UK
        varchar codigo_auxiliar "null"
        varchar descripcion
        double cantidad
        double precio_unitario
        double descuento
        double precio_total_sin_imp
    }
    detalles_adicionales_facturas {
        bigint id PK
        bigint id_detalle FK "-> det_facturas"
        varchar nombre "null"
        varchar valor "null"
    }
    impuestos_detalles_facturas {
        bigint id PK
        bigint id_detalle FK "-> det_facturas, null"
        bigint codigo FK "-> cat_impuestos"
        bigint codigo_porcentaje
        double tarifa
        double base_imponible
        double valor
    }
    info_adicional_facturas {
        bigint id PK
        bigint id_factura FK "-> cab_facturas"
        varchar nombre
        varchar valor
    }
    pagos_facturas {
        bigint id PK
        bigint id_factura FK "-> cab_facturas"
        varchar forma_pago FK "-> cat_formas_pago"
        double total
        bigint plazo "null"
        varchar unidad_tiempo "null"
    }
    retenciones_facturas {
        bigint id PK
        bigint id_factura FK "-> cab_facturas"
        bigint codigo FK "-> cat_impuestos_retencion"
        double tarifa
        double valor
        varchar codigo_porcentaje
    }
    empresas
    establecimientos
    cab_facturas o|--o{ det_facturas : "id_factura"
    cab_facturas ||--o{ info_adicional_facturas : "id_factura"
    cab_facturas ||--o{ pagos_facturas : "id_factura"
    cab_facturas ||--o{ retenciones_facturas : "id_factura"
    det_facturas ||--o{ detalles_adicionales_facturas : "id_detalle"
    det_facturas o|--o{ impuestos_detalles_facturas : "id_detalle"
    empresas ||--o{ cab_facturas : "empresa"
    establecimientos ||--o{ cab_facturas : "empresa,estab"
```

## Nota de crédito

Cabecera, detalles con sus impuestos e información adicional.

```mermaid
erDiagram
    cab_notas_credito {
        bigint id PK
        int ambiente FK,UK "-> cat_ambientes"
        int tipo_emision FK "-> cat_tipo_emision"
        bigint empresa FK,UK "-> empresas"
        varchar cod_doc FK,UK "-> cat_tipo_comprobantes"
        varchar estab FK,UK "-> establecimientos"
        varchar pto_emi UK
        varchar secuencial UK
        varchar clave_acceso UK
        date fecha_emision
        varchar tipo_id_comprador FK "-> cat_tipo_identificacion"
        varchar razon_social_comprador
        varchar id_comprador
        varchar direccion_comprador "null"
        varchar telefono_comprador "null"
        varchar correo_comprador "null"
        double propina
        varchar moneda "null"
        varchar cod_doc_modificado
        varchar num_doc_modificado
        varchar estado_sri
        text mensaje_sri "null"
        timestamp fecha_autorizacion "null"
        varchar estado_consolidacion "null"
        text xml_enviado "null"
        text xml_autorizado "null"
        text pk_cliente UK "null"
        varchar motivo
        date fecha_emision_doc_sustento
        timestamp correo_enviado "null"
    }
    det_notas_credito {
        bigint id PK
        bigint id_nota_credito FK,UK "-> cab_notas_credito"
        varchar codigo_interno UK
        varchar codigo_adicional "null"
        varchar descripcion
        double cantidad
        double precio_unitario
        double descuento
        double precio_total_sin_impuestos
    }
    detalles_adicionales_notas_credito {
        bigint id PK
        bigint id_detalle FK "-> det_notas_credito"
        varchar nombre "null"
        varchar valor "null"
    }
    impuestos_detalles_notas_credito {
        bigint id PK
        bigint id_detalle FK "-> det_notas_credito, null"
        bigint codigo FK "-> cat_impuestos"
        bigint codigo_porcentaje
        double tarifa
        double base_imponible
        double valor
    }
    info_adicional_notas_credito {
        bigint id PK
        bigint id_nota_credito PK,FK "-> cab_notas_credito"
        varchar nombre
        varchar valor
    }
    empresas
    establecimientos
    cab_notas_credito ||--o{ det_notas_credito : "id_nota_credito"
    cab_notas_credito ||--o{ info_adicional_notas_credito : "id_nota_credito"
    det_notas_credito ||--o{ detalles_adicionales_notas_credito : "id_detalle"
    det_notas_credito o|--o{ impuestos_detalles_notas_credito : "id_detalle"
    empresas ||--o{ cab_notas_credito : "empresa"
    establecimientos ||--o{ cab_notas_credito : "empresa,estab"
```

## Nota de débito

Cabecera, motivos, impuestos, pagos e información adicional.

```mermaid
erDiagram
    cab_notas_debito {
        bigint id PK
        int ambiente FK,UK "-> cat_ambientes"
        int tipo_emision FK "-> cat_tipo_emision"
        bigint empresa FK,UK "-> empresas"
        varchar cod_doc FK,UK "-> cat_tipo_comprobantes"
        varchar estab FK,UK "-> establecimientos"
        varchar pto_emi UK
        varchar secuencial UK
        varchar clave_acceso UK
        date fecha_emision
        varchar tipo_id_comprador FK "-> cat_tipo_identificacion"
        varchar razon_social_comprador
        varchar id_comprador
        varchar direccion_comprador "null"
        varchar telefono_comprador "null"
        varchar correo_comprador "null"
        varchar cod_doc_modificado
        varchar num_doc_modificado
        date fecha_emision_doc_sustento
        varchar estado_sri
        text mensaje_sri "null"
        timestamp fecha_autorizacion "null"
        varchar estado_consolidacion "null"
        text xml_enviado "null"
        text xml_autorizado "null"
        text pk_cliente UK "null"
        varchar motivo
        timestamp correo_enviado "null"
    }
    impuestos_notas_debito {
        bigint id PK
        bigint id_nota_debito FK "-> cab_notas_debito"
        int codigo
        int codigo_porcentaje
        double tarifa
        double base_imponible
        double valor
    }
    info_adicional_notas_debito {
        bigint id PK
        bigint id_nota_debito PK,FK "-> cab_notas_debito"
        varchar nombre
        varchar valor
    }
    motivos_nota_debito {
        bigint id PK
        bigint id_nota_debito PK,FK "-> cab_notas_debito"
        varchar razon PK
        double valor PK
    }
    pagos_notas_debito {
        bigint id PK
        bigint id_nota_debito FK "-> cab_notas_debito"
        varchar forma_pago FK "-> cat_formas_pago"
        double total
        bigint plazo "null"
        varchar unidad_tiempo "null"
    }
    empresas
    establecimientos
    cab_notas_debito ||--o{ impuestos_notas_debito : "id_nota_debito"
    cab_notas_debito ||--o{ info_adicional_notas_debito : "id_nota_debito"
    cab_notas_debito ||--o{ motivos_nota_debito : "id_nota_debito"
    cab_notas_debito ||--o{ pagos_notas_debito : "id_nota_debito"
    empresas ||--o{ cab_notas_debito : "empresa"
    establecimientos ||--o{ cab_notas_debito : "empresa,estab"
```

## Liquidación de compra

Cabecera, detalles, pagos, reembolsos y sus impuestos.

```mermaid
erDiagram
    cab_liquidaciones {
        bigint id PK
        bigint ambiente FK,UK "-> cat_ambientes"
        bigint tipo_emision FK "-> cat_tipo_emision"
        bigint empresa FK,UK "-> empresas"
        varchar cod_doc FK,UK "-> cat_tipo_comprobantes"
        varchar estab FK,UK "-> establecimientos"
        varchar pto_emi UK
        varchar secuencial UK
        varchar clave_acceso UK
        date fecha_emision
        varchar tipo_id_proveedor FK "-> cat_tipo_identificacion"
        varchar razon_social_proveedor
        varchar id_proveedor
        varchar direccion_proveedor "null"
        varchar telefono_proveedor "null"
        varchar correo_proveedor "null"
        int cod_doc_reembolso "null"
        text pk_cliente UK "null"
        double propina
        varchar moneda "null"
        varchar estado_sri
        text mensaje_sri "null"
        timestamp fecha_autorizacion "null"
        varchar estado_consolidacion "null"
        text xml_enviado "null"
        text xml_autorizado "null"
        varchar maquina_fiscal_marca "null"
        varchar maquina_fiscal_modelo "null"
        varchar maquina_fiscal_serie "null"
        timestamp correo_enviado "null"
    }
    det_liquidaciones {
        bigint id PK
        bigint id_liquidacion FK,UK "-> cab_liquidaciones, null"
        varchar codigo_principal UK
        varchar codigo_auxiliar "null"
        varchar descripcion
        double cantidad
        double precio_unitario
        double descuento
        double precio_total_sin_imp
    }
    detalles_adicionales_liquidaciones {
        bigint id PK
        bigint id_detalle FK "-> det_liquidaciones"
        varchar nombre "null"
        varchar valor "null"
    }
    impuestos_detalles_liquidaciones {
        bigint id PK
        bigint id_detalle FK "-> det_liquidaciones, null"
        bigint codigo FK "-> cat_impuestos"
        bigint codigo_porcentaje
        double tarifa
        double base_imponible
        double valor
    }
    impuestos_reembolsos_liquidaciones {
        bigint id PK
        bigint id_reembolso_liq FK,UK "-> reembolsos_liquidaciones"
        bigint codigo UK
        bigint codigo_porcentaje UK
        double tarifa
        double base_imponible
        double impuesto
    }
    info_adicional_liquidaciones {
        bigint id PK
        bigint id_liquidacion FK "-> cab_liquidaciones"
        varchar nombre
        varchar valor
    }
    pagos_liquidaciones {
        bigint id PK
        bigint id_liquidacion FK "-> cab_liquidaciones"
        varchar forma_pago FK "-> cat_formas_pago"
        double total
        bigint plazo "null"
        varchar unidad_tiempo "null"
    }
    reembolsos_liquidaciones {
        bigint id PK
        bigint id_liquidacion FK,UK "-> cab_liquidaciones"
        varchar tipo_id_proveedor
        varchar id_proveedor
        varchar cod_pais_pago_proveedor
        varchar tipo_proveedor
        varchar cod_doc_reembolso
        varchar estab_doc_reembolso
        varchar pto_emi_reembolso
        varchar secuencial_reembolso
        date fecha_emision_reembolso
        varchar num_autorizacion_reembolso UK
    }
    empresas
    establecimientos
    cab_liquidaciones o|--o{ det_liquidaciones : "id_liquidacion"
    cab_liquidaciones ||--o{ info_adicional_liquidaciones : "id_liquidacion"
    cab_liquidaciones ||--o{ pagos_liquidaciones : "id_liquidacion"
    cab_liquidaciones ||--o{ reembolsos_liquidaciones : "id_liquidacion"
    det_liquidaciones ||--o{ detalles_adicionales_liquidaciones : "id_detalle"
    det_liquidaciones o|--o{ impuestos_detalles_liquidaciones : "id_detalle"
    empresas ||--o{ cab_liquidaciones : "empresa"
    establecimientos ||--o{ cab_liquidaciones : "empresa,estab"
    reembolsos_liquidaciones ||--o{ impuestos_reembolsos_liquidaciones : "id_reembolso_liq"
```

## Comprobante de retención

Cabecera y documentos sustento con impuestos, retenciones, pagos y reembolsos.

```mermaid
erDiagram
    cab_retenciones {
        bigint id PK
        bigint ambiente FK,UK "-> cat_ambientes"
        bigint tipo_emision FK "-> cat_tipo_emision"
        bigint empresa FK,UK "-> empresas"
        varchar cod_doc FK,UK "-> cat_tipo_comprobantes"
        varchar estab FK,UK "-> establecimientos"
        varchar pto_emi UK
        varchar secuencial UK
        varchar clave_acceso UK
        date fecha_emision
        varchar tipo_id_sujeto_retenido FK "-> cat_tipo_identificacion"
        varchar tipo_sujeto_retenido "null"
        varchar tipo_rel
        varchar razon_social_sujeto_retenido
        varchar id_sujeto_retenido
        varchar direccion_sujeto_retenido "null"
        varchar telefono_sujeto_retenido "null"
        varchar correo_sujeto_retenido "null"
        varchar periodo_fiscal
        text pk_cliente UK "null"
        varchar estado_sri
        text mensaje_sri "null"
        timestamp fecha_autorizacion "null"
        varchar estado_consolidacion "null"
        text xml_enviado "null"
        text xml_autorizado "null"
        timestamp correo_enviado "null"
    }
    docs_sustento_retenciones {
        bigint id PK
        bigint id_retencion FK,UK "-> cab_retenciones"
        varchar cod_sustento
        varchar num_doc_sustento
        date fecha_emision_doc_sustento
        date fecha_registro_fiscal "null"
        varchar num_aut_doc_sustento UK
        varchar pago_ext_loc
        varchar tipo_regi "null"
        varchar pago_efec_pago "null"
        varchar aplic_conv_dob_trib "null"
        varchar pag_ext_suj_ret_nor_leg "null"
        varchar pago_reg_fis "null"
        varchar cod_doc_sustento
    }
    impuestos_doc_sustento {
        bigint id PK
        bigint id_doc_sustento FK,UK "-> docs_sustento_retenciones"
        int codigo FK,UK "-> cat_impuestos"
        int codigo_porcentaje UK
        double base_imponible
        double tarifa
        double valor
    }
    impuestos_reembolsos_doc_sustento {
        bigint id PK
        bigint id_reembolso_doc_sus FK,UK "-> reembolsos_doc_sustento"
        bigint codigo UK
        bigint codigo_porcentaje UK
        double tarifa
        double base_imponible
        double impuesto
    }
    info_adicional_retenciones {
        bigint id PK
        bigint id_retencion PK,FK "-> cab_retenciones"
        varchar nombre
        varchar valor
    }
    pagos_doc_sustento {
        bigint id PK
        bigint id_doc_sustento FK "-> docs_sustento_retenciones"
        varchar forma_pago FK "-> cat_formas_pago"
        double total
        bigint plazo "null"
        varchar unidad_tiempo "null"
    }
    reembolsos_doc_sustento {
        bigint id PK
        bigint id_doc_sustento FK,UK "-> docs_sustento_retenciones"
        varchar tipo_id_proveedor
        varchar id_proveedor
        varchar cod_pais_pago_proveedor
        varchar tipo_proveedor
        varchar cod_doc_reembolso
        varchar estab_doc_reembolso
        varchar pto_emi_reembolso
        varchar secuencial_reembolso
        date fecha_emision_reembolso
        varchar num_autorizacion_reembolso UK
    }
    retenciones_doc_sustento {
        bigint id PK
        bigint id_doc_sustento FK,UK "-> docs_sustento_retenciones"
        int codigo FK,UK "-> cat_impuestos_retencion"
        varchar codigo_retencion UK
        double base_imponible
        double porcentaje_retener
        double valor_retenido
        date fecha_pago_div "null"
        double im_renta_soc "null"
        int ejer_fis_ut_div "null"
        int num_caj_ban "null"
        double prec_caj_ban "null"
    }
    empresas
    establecimientos
    cab_retenciones ||--o{ docs_sustento_retenciones : "id_retencion"
    cab_retenciones ||--o{ info_adicional_retenciones : "id_retencion"
    docs_sustento_retenciones ||--o{ impuestos_doc_sustento : "id_doc_sustento"
    docs_sustento_retenciones ||--o{ pagos_doc_sustento : "id_doc_sustento"
    docs_sustento_retenciones ||--o{ reembolsos_doc_sustento : "id_doc_sustento"
    docs_sustento_retenciones ||--o{ retenciones_doc_sustento : "id_doc_sustento"
    empresas ||--o{ cab_retenciones : "empresa"
    establecimientos ||--o{ cab_retenciones : "empresa,estab"
    reembolsos_doc_sustento ||--o{ impuestos_reembolsos_doc_sustento : "id_reembolso_doc_sus"
```

## Guía de remisión

Cabecera, destinatarios, sus detalles e información adicional.

```mermaid
erDiagram
    cab_guias_remision {
        bigint id PK
        bigint ambiente FK,UK "-> cat_ambientes"
        bigint tipo_emision FK "-> cat_tipo_emision"
        bigint empresa FK,UK "-> empresas"
        varchar cod_doc FK,UK "-> cat_tipo_comprobantes"
        varchar estab FK,UK "-> establecimientos"
        varchar pto_emi UK
        varchar secuencial UK
        varchar clave_acceso UK
        varchar dir_partida
        varchar tipo_id_transportista FK "-> cat_tipo_identificacion"
        varchar razon_social_transportista
        varchar ruc_transportista
        varchar direccion_transportista "null"
        varchar telefono_transportista "null"
        varchar correo_transportista "null"
        date fecha_ini_transporte
        date fecha_fin_transporte
        varchar placa
        text pk_cliente UK "null"
        varchar estado_sri
        text mensaje_sri "null"
        timestamp fecha_autorizacion "null"
        varchar estado_consolidacion "null"
        text xml_enviado "null"
        text xml_autorizado "null"
        timestamp correo_enviado "null"
    }
    destinatarios_guia_remision {
        bigint id PK
        bigint id_guia_remision FK,UK "-> cab_guias_remision"
        varchar id_destinatario UK
        varchar razon_social_destinatario
        varchar dir_destinatario
        varchar motivo_traslado
        varchar doc_aduanero_unico "null"
        varchar cod_estab_destino "null"
        varchar ruta "null"
        varchar cod_doc_sustento "null"
        varchar num_doc_sustento "null"
        varchar num_aut_doc_sustento UK "null"
        date fecha_emision_doc_sustento "null"
    }
    det_destinatarios_guia_rem {
        bigint id PK
        bigint id_destinatario FK,UK "-> destinatarios_guia_remision, null"
        varchar codigo_interno UK
        varchar codigo_adicional "null"
        varchar descripcion
        double cantidad
    }
    detalles_adicionales_destinatarios_guia_rem {
        bigint id PK
        bigint id_detalle FK "-> det_destinatarios_guia_rem"
        varchar nombre "null"
        varchar valor "null"
    }
    info_adicional_guias_remision {
        bigint id PK
        bigint id_guia_remision FK "-> cab_guias_remision"
        varchar nombre
        varchar valor
    }
    empresas
    establecimientos
    cab_guias_remision ||--o{ destinatarios_guia_remision : "id_guia_remision"
    cab_guias_remision ||--o{ info_adicional_guias_remision : "id_guia_remision"
    destinatarios_guia_remision o|--o{ det_destinatarios_guia_rem : "id_destinatario"
    det_destinatarios_guia_rem ||--o{ detalles_adicionales_destinatarios_guia_rem : "id_detalle"
    empresas ||--o{ cab_guias_remision : "empresa"
    establecimientos ||--o{ cab_guias_remision : "empresa,estab"
```

## Catálogos del SRI

Tablas de códigos del SRI y qué tablas los usan (las que no tienen relación las lee el código).

```mermaid
erDiagram
    cat_ambientes {
        int codigo PK
        text nombre
    }
    cat_codigo_sustento {
        varchar codigo PK
        text tipo
        json cod_tipo_comprobante
    }
    cat_documentos_sustento {
        bigint codigo PK
        text tipo
        json transaccion "null"
        json sustento "null"
    }
    cat_formas_pago {
        varchar codigo PK
        text nombre
    }
    cat_impuestos {
        int codigo PK
        text impuesto
    }
    cat_impuestos_retencion {
        int codigo PK
        text descripcion
    }
    cat_retencion_isd {
        int codigo PK
        double porcentaje
        text descripcion
    }
    cat_retencion_iva {
        int codigo PK
        double porcentaje
        text descripcion
    }
    cat_retencion_ivapre_renta {
        int codigo PK
        double porcentaje
        text descripcion
        double tarifa "null"
    }
    cat_retencion_renta {
        bigint id PK
        text descripcion
        double porcentaje_desde
        double porcentaje_hasta
        varchar codigo
    }
    cat_tarifa_ice {
        int codigo PK
        text descripcion
        double tarifa_advalorem "null"
        double tarifa_especifica "null"
    }
    cat_tarifa_iva {
        int codigo PK
        double porcentaje
        text descripcion
    }
    cat_tipo_comprobantes {
        varchar codigo PK
        text nombre
        int cod_portal_sri "null"
    }
    cat_tipo_emision {
        int codigo PK
        text descripcion
    }
    cat_tipo_identificacion {
        varchar codigo PK
        text nombre
    }
    cab_facturas
    cab_guias_remision
    cab_liquidaciones
    cab_notas_credito
    cab_notas_debito
    cab_retenciones
    impuestos_detalles_facturas
    impuestos_detalles_liquidaciones
    impuestos_detalles_notas_credito
    impuestos_doc_sustento
    pagos_doc_sustento
    pagos_facturas
    pagos_liquidaciones
    pagos_notas_debito
    puntos_emision
    retenciones_doc_sustento
    retenciones_facturas
    cat_ambientes ||--o{ cab_facturas : "ambiente"
    cat_ambientes ||--o{ cab_guias_remision : "ambiente"
    cat_ambientes ||--o{ cab_liquidaciones : "ambiente"
    cat_ambientes ||--o{ cab_notas_credito : "ambiente"
    cat_ambientes ||--o{ cab_notas_debito : "ambiente"
    cat_ambientes ||--o{ cab_retenciones : "ambiente"
    cat_ambientes ||--o{ puntos_emision : "ambiente"
    cat_formas_pago ||--o{ pagos_doc_sustento : "forma_pago"
    cat_formas_pago ||--o{ pagos_facturas : "forma_pago"
    cat_formas_pago ||--o{ pagos_liquidaciones : "forma_pago"
    cat_formas_pago ||--o{ pagos_notas_debito : "forma_pago"
    cat_impuestos ||--o{ impuestos_detalles_facturas : "codigo"
    cat_impuestos ||--o{ impuestos_detalles_liquidaciones : "codigo"
    cat_impuestos ||--o{ impuestos_detalles_notas_credito : "codigo"
    cat_impuestos ||--o{ impuestos_doc_sustento : "codigo"
    cat_impuestos_retencion ||--o{ retenciones_doc_sustento : "codigo"
    cat_impuestos_retencion ||--o{ retenciones_facturas : "codigo"
    cat_tipo_comprobantes ||--o{ cab_facturas : "cod_doc"
    cat_tipo_comprobantes ||--o{ cab_guias_remision : "cod_doc"
    cat_tipo_comprobantes ||--o{ cab_liquidaciones : "cod_doc"
    cat_tipo_comprobantes ||--o{ cab_notas_credito : "cod_doc"
    cat_tipo_comprobantes ||--o{ cab_notas_debito : "cod_doc"
    cat_tipo_comprobantes ||--o{ cab_retenciones : "cod_doc"
    cat_tipo_emision ||--o{ cab_facturas : "tipo_emision"
    cat_tipo_emision ||--o{ cab_guias_remision : "tipo_emision"
    cat_tipo_emision ||--o{ cab_liquidaciones : "tipo_emision"
    cat_tipo_emision ||--o{ cab_notas_credito : "tipo_emision"
    cat_tipo_emision ||--o{ cab_notas_debito : "tipo_emision"
    cat_tipo_emision ||--o{ cab_retenciones : "tipo_emision"
    cat_tipo_identificacion ||--o{ cab_facturas : "tipo_id_comprador"
    cat_tipo_identificacion ||--o{ cab_guias_remision : "tipo_id_transportista"
    cat_tipo_identificacion ||--o{ cab_liquidaciones : "tipo_id_proveedor"
    cat_tipo_identificacion ||--o{ cab_notas_credito : "tipo_id_comprador"
    cat_tipo_identificacion ||--o{ cab_notas_debito : "tipo_id_comprador"
    cat_tipo_identificacion ||--o{ cab_retenciones : "tipo_id_sujeto_retenido"
```

## Registro de actividad

Tabla independiente (sin claves foráneas) donde la emisión deja la trazabilidad de cada documento y de cada request o
tarea. Ver `docs/emision-y-logs.md`.

```mermaid
erDiagram
    logs {
        bigint id PK
        varchar tipo
        timestamp fecha
        text mensaje
        varchar modulo
        varchar funcion "null"
        text traceback "null"
        varchar evento "null"
        varchar clave_acceso "null"
        bigint id_empresa "null"
        varchar referencia "null"
        jsonb contexto "null"
    }
```
