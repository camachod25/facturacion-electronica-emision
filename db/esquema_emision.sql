-- Esquema de la base de datos de emision de comprobantes electronicos (SRI Ecuador).
-- Crear una base vacia y ejecutar: psql -d <base> -f db/esquema_emision.sql && psql -d <base> -f db/catalogos_sri.sql
--
-- PostgreSQL database dump
--


-- Dumped from database version 17.7 (Debian 17.7-0+deb13u1)
-- Dumped by pg_dump version 17.7 (Debian 17.7-0+deb13u1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: cab_facturas; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.cab_facturas (
    id bigint NOT NULL,
    ambiente bigint DEFAULT 1 NOT NULL,
    tipo_emision bigint DEFAULT 1 NOT NULL,
    empresa bigint NOT NULL,
    cod_doc character varying(2) DEFAULT '01'::character varying NOT NULL,
    estab character varying(3) NOT NULL,
    pto_emi character varying(3) NOT NULL,
    secuencial character varying(9) NOT NULL,
    clave_acceso character varying(49) NOT NULL,
    fecha_emision date NOT NULL,
    tipo_id_comprador character varying(2) NOT NULL,
    razon_social_comprador character varying(300) NOT NULL,
    id_comprador character varying(20) NOT NULL,
    direccion_comprador character varying(300),
    telefono_comprador character varying(300),
    correo_comprador character varying(300),
    pk_cliente text,
    propina double precision DEFAULT 0 NOT NULL,
    moneda character varying(15),
    estado_sri character varying(200) NOT NULL,
    mensaje_sri text,
    fecha_autorizacion timestamp without time zone,
    estado_consolidacion character varying(200),
    xml_enviado text,
    xml_autorizado text,
    guia_remision character varying(17),
    correo_enviado timestamp without time zone
);


--
-- Name: cab_facturas_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.cab_facturas_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: cab_facturas_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.cab_facturas_id_seq OWNED BY public.cab_facturas.id;


--
-- Name: cab_guias_remision; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.cab_guias_remision (
    id bigint NOT NULL,
    ambiente bigint DEFAULT 1 NOT NULL,
    tipo_emision bigint DEFAULT 1 NOT NULL,
    empresa bigint NOT NULL,
    cod_doc character varying(2) DEFAULT '06'::character varying NOT NULL,
    estab character varying(3) NOT NULL,
    pto_emi character varying(3) NOT NULL,
    secuencial character varying(9) NOT NULL,
    clave_acceso character varying(49) NOT NULL,
    dir_partida character varying(300) NOT NULL,
    tipo_id_transportista character varying(2) NOT NULL,
    razon_social_transportista character varying(300) NOT NULL,
    ruc_transportista character varying(13) NOT NULL,
    direccion_transportista character varying(300),
    telefono_transportista character varying(300),
    correo_transportista character varying(300),
    fecha_ini_transporte date NOT NULL,
    fecha_fin_transporte date NOT NULL,
    placa character varying(20) NOT NULL,
    pk_cliente text,
    estado_sri character varying(200) NOT NULL,
    mensaje_sri text,
    fecha_autorizacion timestamp without time zone,
    estado_consolidacion character varying(200),
    xml_enviado text,
    xml_autorizado text,
    correo_enviado timestamp without time zone
);


--
-- Name: cab_guias_remision_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.cab_guias_remision_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: cab_guias_remision_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.cab_guias_remision_id_seq OWNED BY public.cab_guias_remision.id;


--
-- Name: cab_liquidaciones; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.cab_liquidaciones (
    id bigint NOT NULL,
    ambiente bigint DEFAULT 1 NOT NULL,
    tipo_emision bigint DEFAULT 1 NOT NULL,
    empresa bigint NOT NULL,
    cod_doc character varying(2) DEFAULT '01'::character varying NOT NULL,
    estab character varying(3) NOT NULL,
    pto_emi character varying(3) NOT NULL,
    secuencial character varying(9) NOT NULL,
    clave_acceso character varying(49) NOT NULL,
    fecha_emision date NOT NULL,
    tipo_id_proveedor character varying(2) NOT NULL,
    razon_social_proveedor character varying(300) NOT NULL,
    id_proveedor character varying(20) NOT NULL,
    direccion_proveedor character varying(300),
    telefono_proveedor character varying(300),
    correo_proveedor character varying(300),
    cod_doc_reembolso integer,
    pk_cliente text,
    propina double precision DEFAULT 0 NOT NULL,
    moneda character varying(15),
    estado_sri character varying(200) NOT NULL,
    mensaje_sri text,
    fecha_autorizacion timestamp without time zone,
    estado_consolidacion character varying(200),
    xml_enviado text,
    xml_autorizado text,
    maquina_fiscal_marca character varying(100),
    maquina_fiscal_modelo character varying(100),
    maquina_fiscal_serie character varying(30),
    correo_enviado timestamp without time zone
);


--
-- Name: cab_liquidaciones_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.cab_liquidaciones_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: cab_liquidaciones_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.cab_liquidaciones_id_seq OWNED BY public.cab_liquidaciones.id;


--
-- Name: cab_notas_credito; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.cab_notas_credito (
    id bigint NOT NULL,
    ambiente integer DEFAULT 1 NOT NULL,
    tipo_emision integer DEFAULT 1 NOT NULL,
    empresa bigint NOT NULL,
    cod_doc character varying(2) DEFAULT '04'::character varying NOT NULL,
    estab character varying(3) NOT NULL,
    pto_emi character varying(3) NOT NULL,
    secuencial character varying(9) NOT NULL,
    clave_acceso character varying(49) NOT NULL,
    fecha_emision date NOT NULL,
    tipo_id_comprador character varying(2) NOT NULL,
    razon_social_comprador character varying(300) NOT NULL,
    id_comprador character varying(20) NOT NULL,
    direccion_comprador character varying(300),
    telefono_comprador character varying(20),
    correo_comprador character varying(300),
    propina double precision DEFAULT 0 NOT NULL,
    moneda character varying(15),
    cod_doc_modificado character varying(2) NOT NULL,
    num_doc_modificado character varying(17) NOT NULL,
    estado_sri character varying(200) DEFAULT 'PENDIENTE'::character varying NOT NULL,
    mensaje_sri text,
    fecha_autorizacion timestamp without time zone,
    estado_consolidacion character varying(200),
    xml_enviado text,
    xml_autorizado text,
    pk_cliente text,
    motivo character varying(300) NOT NULL,
    fecha_emision_doc_sustento date NOT NULL,
    correo_enviado timestamp without time zone
);


--
-- Name: cab_notas_credito_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.cab_notas_credito_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: cab_notas_credito_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.cab_notas_credito_id_seq OWNED BY public.cab_notas_credito.id;


--
-- Name: cab_notas_debito; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.cab_notas_debito (
    id bigint NOT NULL,
    ambiente integer DEFAULT 1 NOT NULL,
    tipo_emision integer DEFAULT 1 NOT NULL,
    empresa bigint NOT NULL,
    cod_doc character varying(2) DEFAULT '05'::character varying NOT NULL,
    estab character varying(3) NOT NULL,
    pto_emi character varying(3) NOT NULL,
    secuencial character varying(9) NOT NULL,
    clave_acceso character varying(49) NOT NULL,
    fecha_emision date NOT NULL,
    tipo_id_comprador character varying(2) NOT NULL,
    razon_social_comprador character varying(300) NOT NULL,
    id_comprador character varying(20) NOT NULL,
    direccion_comprador character varying(300),
    telefono_comprador character varying(20),
    correo_comprador character varying(300),
    cod_doc_modificado character varying(2) NOT NULL,
    num_doc_modificado character varying(17) NOT NULL,
    fecha_emision_doc_sustento date NOT NULL,
    estado_sri character varying(200) DEFAULT 'PENDIENTE'::character varying NOT NULL,
    mensaje_sri text,
    fecha_autorizacion timestamp without time zone,
    estado_consolidacion character varying(200),
    xml_enviado text,
    xml_autorizado text,
    pk_cliente text,
    motivo character varying(300) NOT NULL,
    correo_enviado timestamp without time zone
);


--
-- Name: cab_notas_debito_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.cab_notas_debito_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: cab_notas_debito_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.cab_notas_debito_id_seq OWNED BY public.cab_notas_debito.id;


--
-- Name: cab_retenciones; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.cab_retenciones (
    id bigint NOT NULL,
    ambiente bigint DEFAULT 1 NOT NULL,
    tipo_emision bigint DEFAULT 1 NOT NULL,
    empresa bigint NOT NULL,
    cod_doc character varying(2) DEFAULT '01'::character varying NOT NULL,
    estab character varying(3) NOT NULL,
    pto_emi character varying(3) NOT NULL,
    secuencial character varying(9) NOT NULL,
    clave_acceso character varying(49) NOT NULL,
    fecha_emision date NOT NULL,
    tipo_id_sujeto_retenido character varying(2) NOT NULL,
    tipo_sujeto_retenido character varying(2),
    tipo_rel character varying(2) DEFAULT 'SI'::character varying NOT NULL,
    razon_social_sujeto_retenido character varying(300) NOT NULL,
    id_sujeto_retenido character varying(20) NOT NULL,
    direccion_sujeto_retenido character varying(300),
    telefono_sujeto_retenido character varying(300),
    correo_sujeto_retenido character varying(300),
    periodo_fiscal character varying(8) NOT NULL,
    pk_cliente text,
    estado_sri character varying(200) NOT NULL,
    mensaje_sri text,
    fecha_autorizacion timestamp without time zone,
    estado_consolidacion character varying(200),
    xml_enviado text,
    xml_autorizado text,
    correo_enviado timestamp without time zone
);


--
-- Name: cab_retenciones_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.cab_retenciones_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: cab_retenciones_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.cab_retenciones_id_seq OWNED BY public.cab_retenciones.id;


--
-- Name: cat_ambientes; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.cat_ambientes (
    codigo integer NOT NULL,
    nombre text NOT NULL
);


--
-- Name: cat_codigo_sustento; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.cat_codigo_sustento (
    codigo character varying(2) NOT NULL,
    tipo text NOT NULL,
    cod_tipo_comprobante json NOT NULL
);


--
-- Name: cat_documentos_sustento; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.cat_documentos_sustento (
    codigo bigint NOT NULL,
    tipo text NOT NULL,
    transaccion json,
    sustento json
);


--
-- Name: cat_formas_pago; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.cat_formas_pago (
    codigo character varying(2) NOT NULL,
    nombre text NOT NULL
);


--
-- Name: cat_impuestos; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.cat_impuestos (
    codigo integer NOT NULL,
    impuesto text NOT NULL
);


--
-- Name: cat_impuestos_retencion; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.cat_impuestos_retencion (
    codigo integer NOT NULL,
    descripcion text NOT NULL
);


--
-- Name: cat_retencion_isd; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.cat_retencion_isd (
    codigo integer NOT NULL,
    porcentaje double precision NOT NULL,
    descripcion text NOT NULL
);


--
-- Name: cat_retencion_iva; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.cat_retencion_iva (
    codigo integer NOT NULL,
    porcentaje double precision NOT NULL,
    descripcion text NOT NULL
);


--
-- Name: cat_retencion_ivapre_renta; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.cat_retencion_ivapre_renta (
    codigo integer NOT NULL,
    porcentaje double precision NOT NULL,
    descripcion text NOT NULL,
    tarifa double precision
);


--
-- Name: cat_retencion_renta; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.cat_retencion_renta (
    id bigint NOT NULL,
    descripcion text NOT NULL,
    porcentaje_desde double precision NOT NULL,
    porcentaje_hasta double precision NOT NULL,
    codigo character varying NOT NULL
);


--
-- Name: cat_retencion_renta_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.cat_retencion_renta_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: cat_retencion_renta_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.cat_retencion_renta_id_seq OWNED BY public.cat_retencion_renta.id;


--
-- Name: cat_tarifa_ice; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.cat_tarifa_ice (
    codigo integer NOT NULL,
    descripcion text NOT NULL,
    tarifa_advalorem double precision,
    tarifa_especifica double precision
);


--
-- Name: cat_tarifa_iva; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.cat_tarifa_iva (
    codigo integer NOT NULL,
    porcentaje double precision NOT NULL,
    descripcion text NOT NULL
);


--
-- Name: cat_tipo_comprobantes; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.cat_tipo_comprobantes (
    codigo character varying(2) NOT NULL,
    nombre text NOT NULL,
    cod_portal_sri integer
);


--
-- Name: cat_tipo_emision; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.cat_tipo_emision (
    codigo integer NOT NULL,
    descripcion text NOT NULL
);


--
-- Name: cat_tipo_identificacion; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.cat_tipo_identificacion (
    codigo character varying(2) NOT NULL,
    nombre text NOT NULL
);


--
-- Name: destinatarios_guia_remision; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.destinatarios_guia_remision (
    id bigint NOT NULL,
    id_guia_remision bigint NOT NULL,
    id_destinatario character varying(20) NOT NULL,
    razon_social_destinatario character varying(300) NOT NULL,
    dir_destinatario character varying(300) NOT NULL,
    motivo_traslado character varying(300) NOT NULL,
    doc_aduanero_unico character varying(20),
    cod_estab_destino character varying(3),
    ruta character varying(300),
    cod_doc_sustento character varying(2),
    num_doc_sustento character varying(17),
    num_aut_doc_sustento character varying(49),
    fecha_emision_doc_sustento date
);


--
-- Name: destinatarios_guia_remision_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.destinatarios_guia_remision_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: destinatarios_guia_remision_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.destinatarios_guia_remision_id_seq OWNED BY public.destinatarios_guia_remision.id;


--
-- Name: det_destinatarios_guia_rem; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.det_destinatarios_guia_rem (
    id bigint NOT NULL,
    id_destinatario bigint,
    codigo_interno character varying(25) NOT NULL,
    codigo_adicional character varying(25),
    descripcion character varying(300) NOT NULL,
    cantidad double precision NOT NULL
);


--
-- Name: det_destinatarios_guia_rem_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.det_destinatarios_guia_rem_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: det_destinatarios_guia_rem_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.det_destinatarios_guia_rem_id_seq OWNED BY public.det_destinatarios_guia_rem.id;


--
-- Name: det_facturas; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.det_facturas (
    id bigint NOT NULL,
    id_factura bigint,
    codigo_principal character varying(25) NOT NULL,
    codigo_auxiliar character varying(25),
    descripcion character varying(300) NOT NULL,
    cantidad double precision NOT NULL,
    precio_unitario double precision NOT NULL,
    descuento double precision DEFAULT 0 NOT NULL,
    precio_total_sin_imp double precision NOT NULL
);


--
-- Name: det_facturas_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.det_facturas_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: det_facturas_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.det_facturas_id_seq OWNED BY public.det_facturas.id;


--
-- Name: det_liquidaciones; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.det_liquidaciones (
    id bigint NOT NULL,
    id_liquidacion bigint,
    codigo_principal character varying(25) NOT NULL,
    codigo_auxiliar character varying(25),
    descripcion character varying(300) NOT NULL,
    cantidad double precision NOT NULL,
    precio_unitario double precision NOT NULL,
    descuento double precision DEFAULT 0 NOT NULL,
    precio_total_sin_imp double precision NOT NULL
);


--
-- Name: det_liquidaciones_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.det_liquidaciones_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: det_liquidaciones_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.det_liquidaciones_id_seq OWNED BY public.det_liquidaciones.id;


--
-- Name: det_notas_credito; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.det_notas_credito (
    id bigint NOT NULL,
    id_nota_credito bigint NOT NULL,
    codigo_interno character varying(25) NOT NULL,
    codigo_adicional character varying(25),
    descripcion character varying(300) NOT NULL,
    cantidad double precision NOT NULL,
    precio_unitario double precision NOT NULL,
    descuento double precision NOT NULL,
    precio_total_sin_impuestos double precision NOT NULL
);


--
-- Name: det_notas_credito_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.det_notas_credito_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: det_notas_credito_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.det_notas_credito_id_seq OWNED BY public.det_notas_credito.id;


--
-- Name: detalles_adicionales_destinatarios_guia_rem; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.detalles_adicionales_destinatarios_guia_rem (
    id bigint NOT NULL,
    id_detalle bigint NOT NULL,
    nombre character varying(300),
    valor character varying(300)
);


--
-- Name: detalles_adicionales_destinatarios_guia_rem_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.detalles_adicionales_destinatarios_guia_rem_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: detalles_adicionales_destinatarios_guia_rem_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.detalles_adicionales_destinatarios_guia_rem_id_seq OWNED BY public.detalles_adicionales_destinatarios_guia_rem.id;


--
-- Name: detalles_adicionales_facturas; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.detalles_adicionales_facturas (
    id bigint NOT NULL,
    id_detalle bigint NOT NULL,
    nombre character varying(300),
    valor character varying(300)
);


--
-- Name: detalles_adicionales_facturas_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.detalles_adicionales_facturas_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: detalles_adicionales_facturas_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.detalles_adicionales_facturas_id_seq OWNED BY public.detalles_adicionales_facturas.id;


--
-- Name: detalles_adicionales_liquidaciones; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.detalles_adicionales_liquidaciones (
    id bigint NOT NULL,
    id_detalle bigint NOT NULL,
    nombre character varying(300),
    valor character varying(300)
);


--
-- Name: detalles_adicionales_liquidaciones_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.detalles_adicionales_liquidaciones_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: detalles_adicionales_liquidaciones_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.detalles_adicionales_liquidaciones_id_seq OWNED BY public.detalles_adicionales_liquidaciones.id;


--
-- Name: detalles_adicionales_notas_credito; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.detalles_adicionales_notas_credito (
    id bigint NOT NULL,
    id_detalle bigint NOT NULL,
    nombre character varying(300),
    valor character varying(300)
);


--
-- Name: detalles_adicionales_notas_credito_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.detalles_adicionales_notas_credito_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: detalles_adicionales_notas_credito_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.detalles_adicionales_notas_credito_id_seq OWNED BY public.detalles_adicionales_notas_credito.id;


--
-- Name: docs_sustento_retenciones; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.docs_sustento_retenciones (
    id bigint NOT NULL,
    id_retencion bigint NOT NULL,
    cod_sustento character varying(3) NOT NULL,
    num_doc_sustento character varying(17) NOT NULL,
    fecha_emision_doc_sustento date NOT NULL,
    fecha_registro_fiscal date,
    num_aut_doc_sustento character varying(49) NOT NULL,
    pago_ext_loc character varying(2) NOT NULL,
    tipo_regi character varying(2),
    pago_efec_pago character varying(4),
    aplic_conv_dob_trib character varying(2),
    pag_ext_suj_ret_nor_leg character varying(2),
    pago_reg_fis character varying(2),
    cod_doc_sustento character varying(3) NOT NULL
);


--
-- Name: docs_sustento_retenciones_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.docs_sustento_retenciones_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: docs_sustento_retenciones_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.docs_sustento_retenciones_id_seq OWNED BY public.docs_sustento_retenciones.id;


--
-- Name: empresas; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.empresas (
    id bigint NOT NULL,
    ruc character varying(13) NOT NULL,
    razon_social character varying(300) NOT NULL,
    direccion_matriz character varying(350) NOT NULL,
    telefono character varying(15),
    correo character varying(200),
    nombre_comercial character varying(300),
    contribuyente_especial character varying(13),
    obligado_contabilidad character varying(2),
    contribuyente_rimpe character varying(27),
    agente_retencion bigint,
    gran_contribuyente character varying(300),
    firma_elec text NOT NULL,
    logo text DEFAULT 'no-logo.png'::text NOT NULL,
    regimen character varying(100),
    firma_vence date,
    firma_clave_cifrada text
);


--
-- Name: empresas_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.empresas_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: empresas_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.empresas_id_seq OWNED BY public.empresas.id;


--
-- Name: establecimientos; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.establecimientos (
    id bigint NOT NULL,
    id_empresa bigint NOT NULL,
    establecimiento character varying(3) NOT NULL,
    alias text NOT NULL,
    direccion character varying(300) NOT NULL,
    activo boolean DEFAULT true NOT NULL
);


--
-- Name: establecimientos_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.establecimientos_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: establecimientos_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.establecimientos_id_seq OWNED BY public.establecimientos.id;


--
-- Name: impuestos_detalles_facturas; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.impuestos_detalles_facturas (
    id bigint NOT NULL,
    id_detalle bigint,
    codigo bigint NOT NULL,
    codigo_porcentaje bigint NOT NULL,
    tarifa double precision NOT NULL,
    base_imponible double precision NOT NULL,
    valor double precision NOT NULL
);


--
-- Name: impuestos_detalles_facturas_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.impuestos_detalles_facturas_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: impuestos_detalles_facturas_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.impuestos_detalles_facturas_id_seq OWNED BY public.impuestos_detalles_facturas.id;


--
-- Name: impuestos_detalles_liquidaciones; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.impuestos_detalles_liquidaciones (
    id bigint NOT NULL,
    id_detalle bigint,
    codigo bigint NOT NULL,
    codigo_porcentaje bigint NOT NULL,
    tarifa double precision NOT NULL,
    base_imponible double precision NOT NULL,
    valor double precision NOT NULL
);


--
-- Name: impuestos_detalles_liquidaciones_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.impuestos_detalles_liquidaciones_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: impuestos_detalles_liquidaciones_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.impuestos_detalles_liquidaciones_id_seq OWNED BY public.impuestos_detalles_liquidaciones.id;


--
-- Name: impuestos_detalles_notas_credito; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.impuestos_detalles_notas_credito (
    id bigint NOT NULL,
    id_detalle bigint,
    codigo bigint NOT NULL,
    codigo_porcentaje bigint NOT NULL,
    tarifa double precision NOT NULL,
    base_imponible double precision NOT NULL,
    valor double precision NOT NULL
);


--
-- Name: impuestos_detalles_notas_credito_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.impuestos_detalles_notas_credito_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: impuestos_detalles_notas_credito_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.impuestos_detalles_notas_credito_id_seq OWNED BY public.impuestos_detalles_notas_credito.id;


--
-- Name: impuestos_doc_sustento; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.impuestos_doc_sustento (
    id bigint NOT NULL,
    id_doc_sustento bigint NOT NULL,
    codigo integer NOT NULL,
    codigo_porcentaje integer NOT NULL,
    base_imponible double precision NOT NULL,
    tarifa double precision NOT NULL,
    valor double precision NOT NULL
);


--
-- Name: impuestos_doc_sustento_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.impuestos_doc_sustento_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: impuestos_doc_sustento_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.impuestos_doc_sustento_id_seq OWNED BY public.impuestos_doc_sustento.id;


--
-- Name: impuestos_notas_debito; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.impuestos_notas_debito (
    id bigint NOT NULL,
    id_nota_debito bigint NOT NULL,
    codigo integer NOT NULL,
    codigo_porcentaje integer NOT NULL,
    tarifa double precision NOT NULL,
    base_imponible double precision NOT NULL,
    valor double precision NOT NULL
);


--
-- Name: impuestos_notas_debito_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.impuestos_notas_debito_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: impuestos_notas_debito_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.impuestos_notas_debito_id_seq OWNED BY public.impuestos_notas_debito.id;


--
-- Name: impuestos_reembolsos_doc_sustento; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.impuestos_reembolsos_doc_sustento (
    id bigint NOT NULL,
    id_reembolso_doc_sus bigint NOT NULL,
    codigo bigint NOT NULL,
    codigo_porcentaje bigint NOT NULL,
    tarifa double precision NOT NULL,
    base_imponible double precision NOT NULL,
    impuesto double precision NOT NULL
);


--
-- Name: impuestos_reembolsos_doc_sustento_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.impuestos_reembolsos_doc_sustento_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: impuestos_reembolsos_doc_sustento_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.impuestos_reembolsos_doc_sustento_id_seq OWNED BY public.impuestos_reembolsos_doc_sustento.id;


--
-- Name: impuestos_reembolsos_liquidaciones; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.impuestos_reembolsos_liquidaciones (
    id bigint NOT NULL,
    id_reembolso_liq bigint NOT NULL,
    codigo bigint NOT NULL,
    codigo_porcentaje bigint NOT NULL,
    tarifa double precision NOT NULL,
    base_imponible double precision NOT NULL,
    impuesto double precision NOT NULL
);


--
-- Name: impuestos_reembolsos_liquidaciones_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.impuestos_reembolsos_liquidaciones_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: impuestos_reembolsos_liquidaciones_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.impuestos_reembolsos_liquidaciones_id_seq OWNED BY public.impuestos_reembolsos_liquidaciones.id;


--
-- Name: info_adicional_facturas; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.info_adicional_facturas (
    id bigint NOT NULL,
    id_factura bigint NOT NULL,
    nombre character varying(300) NOT NULL,
    valor character varying(300) NOT NULL
);


--
-- Name: info_adicional_facturas_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.info_adicional_facturas_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: info_adicional_facturas_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.info_adicional_facturas_id_seq OWNED BY public.info_adicional_facturas.id;


--
-- Name: info_adicional_guias_remision; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.info_adicional_guias_remision (
    id bigint NOT NULL,
    id_guia_remision bigint NOT NULL,
    nombre character varying(300) NOT NULL,
    valor character varying(300) NOT NULL
);


--
-- Name: info_adicional_guias_remision_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.info_adicional_guias_remision_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: info_adicional_guias_remision_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.info_adicional_guias_remision_id_seq OWNED BY public.info_adicional_guias_remision.id;


--
-- Name: info_adicional_liquidaciones; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.info_adicional_liquidaciones (
    id bigint NOT NULL,
    id_liquidacion bigint NOT NULL,
    nombre character varying(300) NOT NULL,
    valor character varying(300) NOT NULL
);


--
-- Name: info_adicional_liquidaciones_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.info_adicional_liquidaciones_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: info_adicional_liquidaciones_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.info_adicional_liquidaciones_id_seq OWNED BY public.info_adicional_liquidaciones.id;


--
-- Name: info_adicional_notas_credito; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.info_adicional_notas_credito (
    id bigint NOT NULL,
    id_nota_credito bigint NOT NULL,
    nombre character varying(300) NOT NULL,
    valor character varying(300) NOT NULL
);


--
-- Name: info_adicional_notas_credito_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.info_adicional_notas_credito_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: info_adicional_notas_credito_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.info_adicional_notas_credito_id_seq OWNED BY public.info_adicional_notas_credito.id;


--
-- Name: info_adicional_notas_debito; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.info_adicional_notas_debito (
    id bigint NOT NULL,
    id_nota_debito bigint NOT NULL,
    nombre character varying(300) NOT NULL,
    valor character varying(300) NOT NULL
);


--
-- Name: info_adicional_notas_debito_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.info_adicional_notas_debito_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: info_adicional_notas_debito_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.info_adicional_notas_debito_id_seq OWNED BY public.info_adicional_notas_debito.id;


--
-- Name: info_adicional_retenciones; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.info_adicional_retenciones (
    id bigint NOT NULL,
    id_retencion bigint NOT NULL,
    nombre character varying(300) NOT NULL,
    valor character varying(300) NOT NULL
);


--
-- Name: info_adicional_retenciones_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.info_adicional_retenciones_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: info_adicional_retenciones_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.info_adicional_retenciones_id_seq OWNED BY public.info_adicional_retenciones.id;


--
-- Name: motivos_nota_debito; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.motivos_nota_debito (
    id bigint NOT NULL,
    id_nota_debito bigint NOT NULL,
    razon character varying(300) NOT NULL,
    valor double precision NOT NULL
);


--
-- Name: motivos_nota_debito_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.motivos_nota_debito_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: motivos_nota_debito_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.motivos_nota_debito_id_seq OWNED BY public.motivos_nota_debito.id;


--
-- Name: pagos_doc_sustento; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.pagos_doc_sustento (
    id bigint NOT NULL,
    id_doc_sustento bigint NOT NULL,
    forma_pago character varying(2) NOT NULL,
    total double precision NOT NULL,
    plazo bigint,
    unidad_tiempo character varying(10)
);


--
-- Name: pagos_doc_sustento_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.pagos_doc_sustento_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: pagos_doc_sustento_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.pagos_doc_sustento_id_seq OWNED BY public.pagos_doc_sustento.id;


--
-- Name: pagos_facturas; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.pagos_facturas (
    id bigint NOT NULL,
    id_factura bigint NOT NULL,
    forma_pago character varying(2) NOT NULL,
    total double precision NOT NULL,
    plazo bigint,
    unidad_tiempo character varying(10)
);


--
-- Name: pagos_facturas_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.pagos_facturas_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: pagos_facturas_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.pagos_facturas_id_seq OWNED BY public.pagos_facturas.id;


--
-- Name: pagos_liquidaciones; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.pagos_liquidaciones (
    id bigint NOT NULL,
    id_liquidacion bigint NOT NULL,
    forma_pago character varying(2) NOT NULL,
    total double precision NOT NULL,
    plazo bigint,
    unidad_tiempo character varying(10)
);


--
-- Name: pagos_liquidaciones_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.pagos_liquidaciones_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: pagos_liquidaciones_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.pagos_liquidaciones_id_seq OWNED BY public.pagos_liquidaciones.id;


--
-- Name: pagos_notas_debito; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.pagos_notas_debito (
    id bigint NOT NULL,
    id_nota_debito bigint NOT NULL,
    forma_pago character varying(2) NOT NULL,
    total double precision NOT NULL,
    plazo bigint,
    unidad_tiempo character varying(10)
);


--
-- Name: pagos_notas_debito_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.pagos_notas_debito_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: pagos_notas_debito_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.pagos_notas_debito_id_seq OWNED BY public.pagos_notas_debito.id;


--
-- Name: puntos_emision; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.puntos_emision (
    id bigint NOT NULL,
    id_establecimiento bigint NOT NULL,
    punto_emision character varying(3) NOT NULL,
    factura bigint DEFAULT 0 NOT NULL,
    nota_deb bigint DEFAULT 0 NOT NULL,
    nota_cred bigint DEFAULT 0 NOT NULL,
    comp_ret bigint DEFAULT 0 NOT NULL,
    liq_com bigint DEFAULT 0 NOT NULL,
    guia_rem bigint DEFAULT 0 NOT NULL,
    activo boolean DEFAULT true NOT NULL,
    ambiente bigint NOT NULL,
    info_adicional text
);


--
-- Name: puntos_emision_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.puntos_emision_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: puntos_emision_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.puntos_emision_id_seq OWNED BY public.puntos_emision.id;


--
-- Name: reembolsos_doc_sustento; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.reembolsos_doc_sustento (
    id bigint NOT NULL,
    id_doc_sustento bigint NOT NULL,
    tipo_id_proveedor character varying(2) NOT NULL,
    id_proveedor character varying(20) NOT NULL,
    cod_pais_pago_proveedor character varying(3) NOT NULL,
    tipo_proveedor character varying(2) NOT NULL,
    cod_doc_reembolso character varying(2) NOT NULL,
    estab_doc_reembolso character varying(3) NOT NULL,
    pto_emi_reembolso character varying(3) NOT NULL,
    secuencial_reembolso character varying(9) NOT NULL,
    fecha_emision_reembolso date NOT NULL,
    num_autorizacion_reembolso character varying(49) NOT NULL
);


--
-- Name: reembolsos_doc_sustento_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.reembolsos_doc_sustento_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: reembolsos_doc_sustento_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.reembolsos_doc_sustento_id_seq OWNED BY public.reembolsos_doc_sustento.id;


--
-- Name: reembolsos_liquidaciones; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.reembolsos_liquidaciones (
    id bigint NOT NULL,
    id_liquidacion bigint NOT NULL,
    tipo_id_proveedor character varying(2) NOT NULL,
    id_proveedor character varying(20) NOT NULL,
    cod_pais_pago_proveedor character varying(3) NOT NULL,
    tipo_proveedor character varying(2) NOT NULL,
    cod_doc_reembolso character varying(2) NOT NULL,
    estab_doc_reembolso character varying(3) NOT NULL,
    pto_emi_reembolso character varying(3) NOT NULL,
    secuencial_reembolso character varying(9) NOT NULL,
    fecha_emision_reembolso date NOT NULL,
    num_autorizacion_reembolso character varying(49) NOT NULL
);


--
-- Name: reembolsos_liquidaciones_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.reembolsos_liquidaciones_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: reembolsos_liquidaciones_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.reembolsos_liquidaciones_id_seq OWNED BY public.reembolsos_liquidaciones.id;


--
-- Name: retenciones_doc_sustento; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.retenciones_doc_sustento (
    id bigint NOT NULL,
    id_doc_sustento bigint NOT NULL,
    codigo integer NOT NULL,
    codigo_retencion character varying NOT NULL,
    base_imponible double precision NOT NULL,
    porcentaje_retener double precision NOT NULL,
    valor_retenido double precision NOT NULL,
    fecha_pago_div date,
    im_renta_soc double precision,
    ejer_fis_ut_div integer,
    num_caj_ban integer,
    prec_caj_ban double precision
);


--
-- Name: retenciones_doc_sustento_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.retenciones_doc_sustento_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: retenciones_doc_sustento_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.retenciones_doc_sustento_id_seq OWNED BY public.retenciones_doc_sustento.id;


--
-- Name: retenciones_facturas; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.retenciones_facturas (
    id bigint NOT NULL,
    id_factura bigint NOT NULL,
    codigo bigint NOT NULL,
    tarifa double precision NOT NULL,
    valor double precision NOT NULL,
    codigo_porcentaje character varying(10) NOT NULL
);


--
-- Name: retenciones_facturas_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.retenciones_facturas_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: retenciones_facturas_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.retenciones_facturas_id_seq OWNED BY public.retenciones_facturas.id;


--
-- Name: cab_facturas id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_facturas ALTER COLUMN id SET DEFAULT nextval('public.cab_facturas_id_seq'::regclass);


--
-- Name: cab_guias_remision id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_guias_remision ALTER COLUMN id SET DEFAULT nextval('public.cab_guias_remision_id_seq'::regclass);


--
-- Name: cab_liquidaciones id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_liquidaciones ALTER COLUMN id SET DEFAULT nextval('public.cab_liquidaciones_id_seq'::regclass);


--
-- Name: cab_notas_credito id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_notas_credito ALTER COLUMN id SET DEFAULT nextval('public.cab_notas_credito_id_seq'::regclass);


--
-- Name: cab_notas_debito id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_notas_debito ALTER COLUMN id SET DEFAULT nextval('public.cab_notas_debito_id_seq'::regclass);


--
-- Name: cab_retenciones id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_retenciones ALTER COLUMN id SET DEFAULT nextval('public.cab_retenciones_id_seq'::regclass);


--
-- Name: cat_retencion_renta id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cat_retencion_renta ALTER COLUMN id SET DEFAULT nextval('public.cat_retencion_renta_id_seq'::regclass);


--
-- Name: destinatarios_guia_remision id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.destinatarios_guia_remision ALTER COLUMN id SET DEFAULT nextval('public.destinatarios_guia_remision_id_seq'::regclass);


--
-- Name: det_destinatarios_guia_rem id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.det_destinatarios_guia_rem ALTER COLUMN id SET DEFAULT nextval('public.det_destinatarios_guia_rem_id_seq'::regclass);


--
-- Name: det_facturas id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.det_facturas ALTER COLUMN id SET DEFAULT nextval('public.det_facturas_id_seq'::regclass);


--
-- Name: det_liquidaciones id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.det_liquidaciones ALTER COLUMN id SET DEFAULT nextval('public.det_liquidaciones_id_seq'::regclass);


--
-- Name: det_notas_credito id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.det_notas_credito ALTER COLUMN id SET DEFAULT nextval('public.det_notas_credito_id_seq'::regclass);


--
-- Name: detalles_adicionales_destinatarios_guia_rem id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.detalles_adicionales_destinatarios_guia_rem ALTER COLUMN id SET DEFAULT nextval('public.detalles_adicionales_destinatarios_guia_rem_id_seq'::regclass);


--
-- Name: detalles_adicionales_facturas id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.detalles_adicionales_facturas ALTER COLUMN id SET DEFAULT nextval('public.detalles_adicionales_facturas_id_seq'::regclass);


--
-- Name: detalles_adicionales_liquidaciones id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.detalles_adicionales_liquidaciones ALTER COLUMN id SET DEFAULT nextval('public.detalles_adicionales_liquidaciones_id_seq'::regclass);


--
-- Name: detalles_adicionales_notas_credito id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.detalles_adicionales_notas_credito ALTER COLUMN id SET DEFAULT nextval('public.detalles_adicionales_notas_credito_id_seq'::regclass);


--
-- Name: docs_sustento_retenciones id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.docs_sustento_retenciones ALTER COLUMN id SET DEFAULT nextval('public.docs_sustento_retenciones_id_seq'::regclass);


--
-- Name: empresas id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.empresas ALTER COLUMN id SET DEFAULT nextval('public.empresas_id_seq'::regclass);


--
-- Name: establecimientos id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.establecimientos ALTER COLUMN id SET DEFAULT nextval('public.establecimientos_id_seq'::regclass);


--
-- Name: impuestos_detalles_facturas id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_detalles_facturas ALTER COLUMN id SET DEFAULT nextval('public.impuestos_detalles_facturas_id_seq'::regclass);


--
-- Name: impuestos_detalles_liquidaciones id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_detalles_liquidaciones ALTER COLUMN id SET DEFAULT nextval('public.impuestos_detalles_liquidaciones_id_seq'::regclass);


--
-- Name: impuestos_detalles_notas_credito id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_detalles_notas_credito ALTER COLUMN id SET DEFAULT nextval('public.impuestos_detalles_notas_credito_id_seq'::regclass);


--
-- Name: impuestos_doc_sustento id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_doc_sustento ALTER COLUMN id SET DEFAULT nextval('public.impuestos_doc_sustento_id_seq'::regclass);


--
-- Name: impuestos_notas_debito id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_notas_debito ALTER COLUMN id SET DEFAULT nextval('public.impuestos_notas_debito_id_seq'::regclass);


--
-- Name: impuestos_reembolsos_doc_sustento id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_reembolsos_doc_sustento ALTER COLUMN id SET DEFAULT nextval('public.impuestos_reembolsos_doc_sustento_id_seq'::regclass);


--
-- Name: impuestos_reembolsos_liquidaciones id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_reembolsos_liquidaciones ALTER COLUMN id SET DEFAULT nextval('public.impuestos_reembolsos_liquidaciones_id_seq'::regclass);


--
-- Name: info_adicional_facturas id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.info_adicional_facturas ALTER COLUMN id SET DEFAULT nextval('public.info_adicional_facturas_id_seq'::regclass);


--
-- Name: info_adicional_guias_remision id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.info_adicional_guias_remision ALTER COLUMN id SET DEFAULT nextval('public.info_adicional_guias_remision_id_seq'::regclass);


--
-- Name: info_adicional_liquidaciones id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.info_adicional_liquidaciones ALTER COLUMN id SET DEFAULT nextval('public.info_adicional_liquidaciones_id_seq'::regclass);


--
-- Name: info_adicional_notas_credito id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.info_adicional_notas_credito ALTER COLUMN id SET DEFAULT nextval('public.info_adicional_notas_credito_id_seq'::regclass);


--
-- Name: info_adicional_notas_debito id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.info_adicional_notas_debito ALTER COLUMN id SET DEFAULT nextval('public.info_adicional_notas_debito_id_seq'::regclass);


--
-- Name: info_adicional_retenciones id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.info_adicional_retenciones ALTER COLUMN id SET DEFAULT nextval('public.info_adicional_retenciones_id_seq'::regclass);


--
-- Name: motivos_nota_debito id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.motivos_nota_debito ALTER COLUMN id SET DEFAULT nextval('public.motivos_nota_debito_id_seq'::regclass);


--
-- Name: pagos_doc_sustento id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.pagos_doc_sustento ALTER COLUMN id SET DEFAULT nextval('public.pagos_doc_sustento_id_seq'::regclass);


--
-- Name: pagos_facturas id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.pagos_facturas ALTER COLUMN id SET DEFAULT nextval('public.pagos_facturas_id_seq'::regclass);


--
-- Name: pagos_liquidaciones id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.pagos_liquidaciones ALTER COLUMN id SET DEFAULT nextval('public.pagos_liquidaciones_id_seq'::regclass);


--
-- Name: pagos_notas_debito id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.pagos_notas_debito ALTER COLUMN id SET DEFAULT nextval('public.pagos_notas_debito_id_seq'::regclass);


--
-- Name: puntos_emision id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.puntos_emision ALTER COLUMN id SET DEFAULT nextval('public.puntos_emision_id_seq'::regclass);


--
-- Name: reembolsos_doc_sustento id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reembolsos_doc_sustento ALTER COLUMN id SET DEFAULT nextval('public.reembolsos_doc_sustento_id_seq'::regclass);


--
-- Name: reembolsos_liquidaciones id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reembolsos_liquidaciones ALTER COLUMN id SET DEFAULT nextval('public.reembolsos_liquidaciones_id_seq'::regclass);


--
-- Name: retenciones_doc_sustento id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.retenciones_doc_sustento ALTER COLUMN id SET DEFAULT nextval('public.retenciones_doc_sustento_id_seq'::regclass);


--
-- Name: retenciones_facturas id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.retenciones_facturas ALTER COLUMN id SET DEFAULT nextval('public.retenciones_facturas_id_seq'::regclass);


--
-- Name: cab_facturas cab_facturas_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_facturas
    ADD CONSTRAINT cab_facturas_pkey PRIMARY KEY (id);


--
-- Name: cab_guias_remision cab_guias_remision_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_guias_remision
    ADD CONSTRAINT cab_guias_remision_pkey PRIMARY KEY (id);


--
-- Name: cab_liquidaciones cab_liquidaciones_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_liquidaciones
    ADD CONSTRAINT cab_liquidaciones_pkey PRIMARY KEY (id);


--
-- Name: cab_notas_credito cab_notas_credito_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_notas_credito
    ADD CONSTRAINT cab_notas_credito_pkey PRIMARY KEY (id);


--
-- Name: cab_notas_debito cab_notas_debito_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_notas_debito
    ADD CONSTRAINT cab_notas_debito_pkey PRIMARY KEY (id);


--
-- Name: cab_retenciones cab_retenciones_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_retenciones
    ADD CONSTRAINT cab_retenciones_pkey PRIMARY KEY (id);


--
-- Name: cat_ambientes cat_ambientes_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cat_ambientes
    ADD CONSTRAINT cat_ambientes_pkey PRIMARY KEY (codigo);


--
-- Name: cat_codigo_sustento cat_codigo_sustento_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cat_codigo_sustento
    ADD CONSTRAINT cat_codigo_sustento_pkey PRIMARY KEY (codigo);


--
-- Name: cat_documentos_sustento cat_documentos_sustento_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cat_documentos_sustento
    ADD CONSTRAINT cat_documentos_sustento_pkey PRIMARY KEY (codigo);


--
-- Name: cat_formas_pago cat_formas_pago_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cat_formas_pago
    ADD CONSTRAINT cat_formas_pago_pkey PRIMARY KEY (codigo);


--
-- Name: cat_impuestos cat_impuestos_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cat_impuestos
    ADD CONSTRAINT cat_impuestos_pkey PRIMARY KEY (codigo);


--
-- Name: cat_impuestos_retencion cat_impuestos_retencion_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cat_impuestos_retencion
    ADD CONSTRAINT cat_impuestos_retencion_pkey PRIMARY KEY (codigo);


--
-- Name: cat_retencion_isd cat_retencion_isd_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cat_retencion_isd
    ADD CONSTRAINT cat_retencion_isd_pkey PRIMARY KEY (codigo);


--
-- Name: cat_retencion_iva cat_retencion_iva_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cat_retencion_iva
    ADD CONSTRAINT cat_retencion_iva_pkey PRIMARY KEY (codigo);


--
-- Name: cat_retencion_ivapre_renta cat_retencion_ivapre_renta_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cat_retencion_ivapre_renta
    ADD CONSTRAINT cat_retencion_ivapre_renta_pkey PRIMARY KEY (codigo);


--
-- Name: cat_retencion_renta cat_retencion_renta_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cat_retencion_renta
    ADD CONSTRAINT cat_retencion_renta_pkey PRIMARY KEY (id);


--
-- Name: cat_tarifa_ice cat_tarifa_ice_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cat_tarifa_ice
    ADD CONSTRAINT cat_tarifa_ice_pkey PRIMARY KEY (codigo);


--
-- Name: cat_tarifa_iva cat_tarifa_iva_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cat_tarifa_iva
    ADD CONSTRAINT cat_tarifa_iva_pkey PRIMARY KEY (codigo);


--
-- Name: cat_tipo_comprobantes cat_tipo_comprobantes_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cat_tipo_comprobantes
    ADD CONSTRAINT cat_tipo_comprobantes_pkey PRIMARY KEY (codigo);


--
-- Name: cat_tipo_emision cat_tipo_emision_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cat_tipo_emision
    ADD CONSTRAINT cat_tipo_emision_pkey PRIMARY KEY (codigo);


--
-- Name: cat_tipo_identificacion cat_tipo_identificacion_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cat_tipo_identificacion
    ADD CONSTRAINT cat_tipo_identificacion_pkey PRIMARY KEY (codigo);


--
-- Name: destinatarios_guia_remision destinatarios_guia_remision_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.destinatarios_guia_remision
    ADD CONSTRAINT destinatarios_guia_remision_pkey PRIMARY KEY (id);


--
-- Name: det_destinatarios_guia_rem det_destinatarios_guia_rem_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.det_destinatarios_guia_rem
    ADD CONSTRAINT det_destinatarios_guia_rem_pkey PRIMARY KEY (id);


--
-- Name: det_facturas det_facturas_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.det_facturas
    ADD CONSTRAINT det_facturas_pkey PRIMARY KEY (id);


--
-- Name: det_liquidaciones det_liquidaciones_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.det_liquidaciones
    ADD CONSTRAINT det_liquidaciones_pkey PRIMARY KEY (id);


--
-- Name: det_notas_credito det_notas_credito_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.det_notas_credito
    ADD CONSTRAINT det_notas_credito_pkey PRIMARY KEY (id);


--
-- Name: detalles_adicionales_destinatarios_guia_rem detalles_adicionales_destinatarios_guia_rem_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.detalles_adicionales_destinatarios_guia_rem
    ADD CONSTRAINT detalles_adicionales_destinatarios_guia_rem_pkey PRIMARY KEY (id);


--
-- Name: detalles_adicionales_facturas detalles_adicionales_facturas_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.detalles_adicionales_facturas
    ADD CONSTRAINT detalles_adicionales_facturas_pkey PRIMARY KEY (id);


--
-- Name: detalles_adicionales_liquidaciones detalles_adicionales_liquidaciones_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.detalles_adicionales_liquidaciones
    ADD CONSTRAINT detalles_adicionales_liquidaciones_pkey PRIMARY KEY (id);


--
-- Name: detalles_adicionales_notas_credito detalles_adicionales_notas_credito_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.detalles_adicionales_notas_credito
    ADD CONSTRAINT detalles_adicionales_notas_credito_pkey PRIMARY KEY (id);


--
-- Name: docs_sustento_retenciones docs_sustento_retenciones_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.docs_sustento_retenciones
    ADD CONSTRAINT docs_sustento_retenciones_pkey PRIMARY KEY (id);


--
-- Name: empresas empresas_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.empresas
    ADD CONSTRAINT empresas_pkey PRIMARY KEY (id);


--
-- Name: establecimientos establecimientos_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.establecimientos
    ADD CONSTRAINT establecimientos_pkey PRIMARY KEY (id);


--
-- Name: impuestos_detalles_facturas impuestos_detalles_facturas_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_detalles_facturas
    ADD CONSTRAINT impuestos_detalles_facturas_pkey PRIMARY KEY (id);


--
-- Name: impuestos_detalles_liquidaciones impuestos_detalles_liquidaciones_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_detalles_liquidaciones
    ADD CONSTRAINT impuestos_detalles_liquidaciones_pkey PRIMARY KEY (id);


--
-- Name: impuestos_detalles_notas_credito impuestos_detalles_notas_credito_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_detalles_notas_credito
    ADD CONSTRAINT impuestos_detalles_notas_credito_pkey PRIMARY KEY (id);


--
-- Name: impuestos_doc_sustento impuestos_doc_sustento_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_doc_sustento
    ADD CONSTRAINT impuestos_doc_sustento_pkey PRIMARY KEY (id);


--
-- Name: impuestos_notas_debito impuestos_notas_debito_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_notas_debito
    ADD CONSTRAINT impuestos_notas_debito_pkey PRIMARY KEY (id);


--
-- Name: impuestos_reembolsos_doc_sustento impuestos_reembolsos_doc_sustento_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_reembolsos_doc_sustento
    ADD CONSTRAINT impuestos_reembolsos_doc_sustento_pkey PRIMARY KEY (id);


--
-- Name: impuestos_reembolsos_doc_sustento impuestos_reembolsos_liquidac_id_reembolso_doc_sus_codigo_codig; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_reembolsos_doc_sustento
    ADD CONSTRAINT impuestos_reembolsos_liquidac_id_reembolso_doc_sus_codigo_codig UNIQUE (id_reembolso_doc_sus, codigo, codigo_porcentaje);


--
-- Name: impuestos_reembolsos_liquidaciones impuestos_reembolsos_liquidac_id_reembolso_liq_codigo_codig_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_reembolsos_liquidaciones
    ADD CONSTRAINT impuestos_reembolsos_liquidac_id_reembolso_liq_codigo_codig_key UNIQUE (id_reembolso_liq, codigo, codigo_porcentaje);


--
-- Name: impuestos_reembolsos_liquidaciones impuestos_reembolsos_liquidaciones_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_reembolsos_liquidaciones
    ADD CONSTRAINT impuestos_reembolsos_liquidaciones_pkey PRIMARY KEY (id);


--
-- Name: info_adicional_facturas info_adicional_facturas_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.info_adicional_facturas
    ADD CONSTRAINT info_adicional_facturas_pkey PRIMARY KEY (id);


--
-- Name: info_adicional_guias_remision info_adicional_guias_remision_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.info_adicional_guias_remision
    ADD CONSTRAINT info_adicional_guias_remision_pkey PRIMARY KEY (id);


--
-- Name: info_adicional_liquidaciones info_adicional_liquidaciones_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.info_adicional_liquidaciones
    ADD CONSTRAINT info_adicional_liquidaciones_pkey PRIMARY KEY (id);


--
-- Name: info_adicional_notas_credito info_adicional_notas_credito_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.info_adicional_notas_credito
    ADD CONSTRAINT info_adicional_notas_credito_pkey PRIMARY KEY (id, id_nota_credito);


--
-- Name: info_adicional_notas_debito info_adicional_notas_debito_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.info_adicional_notas_debito
    ADD CONSTRAINT info_adicional_notas_debito_pkey PRIMARY KEY (id, id_nota_debito);


--
-- Name: info_adicional_retenciones info_adicional_retenciones_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.info_adicional_retenciones
    ADD CONSTRAINT info_adicional_retenciones_pkey PRIMARY KEY (id, id_retencion);


--
-- Name: motivos_nota_debito motivos_nota_debito_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.motivos_nota_debito
    ADD CONSTRAINT motivos_nota_debito_pkey PRIMARY KEY (id, id_nota_debito, razon, valor);


--
-- Name: pagos_doc_sustento pagos_doc_sustento_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.pagos_doc_sustento
    ADD CONSTRAINT pagos_doc_sustento_pkey PRIMARY KEY (id);


--
-- Name: pagos_facturas pagos_facturas_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.pagos_facturas
    ADD CONSTRAINT pagos_facturas_pkey PRIMARY KEY (id);


--
-- Name: pagos_liquidaciones pagos_liquidaciones_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.pagos_liquidaciones
    ADD CONSTRAINT pagos_liquidaciones_pkey PRIMARY KEY (id);


--
-- Name: pagos_notas_debito pagos_notas_debito_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.pagos_notas_debito
    ADD CONSTRAINT pagos_notas_debito_pkey PRIMARY KEY (id);


--
-- Name: puntos_emision puntos_emision_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.puntos_emision
    ADD CONSTRAINT puntos_emision_pkey PRIMARY KEY (id);


--
-- Name: reembolsos_doc_sustento reembolsos_doc_sustento_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reembolsos_doc_sustento
    ADD CONSTRAINT reembolsos_doc_sustento_pkey PRIMARY KEY (id);


--
-- Name: reembolsos_liquidaciones reembolsos_liquidaciones_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reembolsos_liquidaciones
    ADD CONSTRAINT reembolsos_liquidaciones_pkey PRIMARY KEY (id);


--
-- Name: retenciones_doc_sustento retenciones_doc_sustento_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.retenciones_doc_sustento
    ADD CONSTRAINT retenciones_doc_sustento_pkey PRIMARY KEY (id);


--
-- Name: retenciones_facturas retenciones_facturas_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.retenciones_facturas
    ADD CONSTRAINT retenciones_facturas_pkey PRIMARY KEY (id);


--
-- Name: cab_facturas uq_claveacceso_fact; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_facturas
    ADD CONSTRAINT uq_claveacceso_fact UNIQUE (clave_acceso);


--
-- Name: cab_guias_remision uq_claveacceso_guia_rem; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_guias_remision
    ADD CONSTRAINT uq_claveacceso_guia_rem UNIQUE (clave_acceso);


--
-- Name: cab_liquidaciones uq_claveacceso_liq; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_liquidaciones
    ADD CONSTRAINT uq_claveacceso_liq UNIQUE (clave_acceso);


--
-- Name: cab_notas_credito uq_claveacceso_notacred; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_notas_credito
    ADD CONSTRAINT uq_claveacceso_notacred UNIQUE (clave_acceso);


--
-- Name: cab_notas_debito uq_claveacceso_notadeb; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_notas_debito
    ADD CONSTRAINT uq_claveacceso_notadeb UNIQUE (clave_acceso);


--
-- Name: cab_retenciones uq_claveacceso_ret; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_retenciones
    ADD CONSTRAINT uq_claveacceso_ret UNIQUE (clave_acceso);


--
-- Name: cab_facturas uq_comprobante_fact; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_facturas
    ADD CONSTRAINT uq_comprobante_fact UNIQUE (ambiente, empresa, estab, pto_emi, secuencial, cod_doc);


--
-- Name: cab_guias_remision uq_comprobante_guia_rem; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_guias_remision
    ADD CONSTRAINT uq_comprobante_guia_rem UNIQUE (ambiente, empresa, estab, pto_emi, secuencial, cod_doc);


--
-- Name: cab_liquidaciones uq_comprobante_liq; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_liquidaciones
    ADD CONSTRAINT uq_comprobante_liq UNIQUE (ambiente, empresa, estab, pto_emi, secuencial, cod_doc);


--
-- Name: cab_notas_credito uq_comprobante_notacred; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_notas_credito
    ADD CONSTRAINT uq_comprobante_notacred UNIQUE (ambiente, empresa, cod_doc, estab, pto_emi, secuencial);


--
-- Name: cab_notas_debito uq_comprobante_notadeb; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_notas_debito
    ADD CONSTRAINT uq_comprobante_notadeb UNIQUE (ambiente, empresa, cod_doc, estab, pto_emi, secuencial);


--
-- Name: cab_retenciones uq_comprobante_ret; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_retenciones
    ADD CONSTRAINT uq_comprobante_ret UNIQUE (ambiente, empresa, estab, pto_emi, secuencial, cod_doc);


--
-- Name: destinatarios_guia_remision uq_destinatario; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.destinatarios_guia_remision
    ADD CONSTRAINT uq_destinatario UNIQUE (id_guia_remision, id_destinatario, num_aut_doc_sustento);


--
-- Name: det_destinatarios_guia_rem uq_detalle_destinatario; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.det_destinatarios_guia_rem
    ADD CONSTRAINT uq_detalle_destinatario UNIQUE (id_destinatario, codigo_interno);


--
-- Name: det_facturas uq_detalle_factura; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.det_facturas
    ADD CONSTRAINT uq_detalle_factura UNIQUE (id_factura, codigo_principal);


--
-- Name: det_liquidaciones uq_detalle_liquidacion; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.det_liquidaciones
    ADD CONSTRAINT uq_detalle_liquidacion UNIQUE (id_liquidacion, codigo_principal);


--
-- Name: det_notas_credito uq_detalle_notacred; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.det_notas_credito
    ADD CONSTRAINT uq_detalle_notacred UNIQUE (id_nota_credito, codigo_interno);


--
-- Name: docs_sustento_retenciones uq_doc_sustento; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.docs_sustento_retenciones
    ADD CONSTRAINT uq_doc_sustento UNIQUE (id_retencion, num_aut_doc_sustento);


--
-- Name: establecimientos uq_estab_empresa; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.establecimientos
    ADD CONSTRAINT uq_estab_empresa UNIQUE (id_empresa, establecimiento);


--
-- Name: puntos_emision uq_estab_pto_ambiente; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.puntos_emision
    ADD CONSTRAINT uq_estab_pto_ambiente UNIQUE (id_establecimiento, punto_emision, ambiente);


--
-- Name: impuestos_doc_sustento uq_impuesto; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_doc_sustento
    ADD CONSTRAINT uq_impuesto UNIQUE (id_doc_sustento, codigo, codigo_porcentaje);


--
-- Name: cab_facturas uq_pkcliente_fact; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_facturas
    ADD CONSTRAINT uq_pkcliente_fact UNIQUE (pk_cliente);


--
-- Name: cab_guias_remision uq_pkcliente_guia_rem; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_guias_remision
    ADD CONSTRAINT uq_pkcliente_guia_rem UNIQUE (pk_cliente);


--
-- Name: cab_liquidaciones uq_pkcliente_liq; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_liquidaciones
    ADD CONSTRAINT uq_pkcliente_liq UNIQUE (pk_cliente);


--
-- Name: cab_notas_credito uq_pkcliente_notacred; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_notas_credito
    ADD CONSTRAINT uq_pkcliente_notacred UNIQUE (pk_cliente);


--
-- Name: cab_notas_debito uq_pkcliente_notadeb; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_notas_debito
    ADD CONSTRAINT uq_pkcliente_notadeb UNIQUE (pk_cliente);


--
-- Name: cab_retenciones uq_pkcliente_ret; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_retenciones
    ADD CONSTRAINT uq_pkcliente_ret UNIQUE (pk_cliente);


--
-- Name: reembolsos_liquidaciones uq_reembolso; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reembolsos_liquidaciones
    ADD CONSTRAINT uq_reembolso UNIQUE (id_liquidacion, num_autorizacion_reembolso);


--
-- Name: reembolsos_doc_sustento uq_reembolso_docsus; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reembolsos_doc_sustento
    ADD CONSTRAINT uq_reembolso_docsus UNIQUE (id_doc_sustento, num_autorizacion_reembolso);


--
-- Name: retenciones_doc_sustento uq_retencion; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.retenciones_doc_sustento
    ADD CONSTRAINT uq_retencion UNIQUE (id_doc_sustento, codigo, codigo_retencion);


--
-- Name: empresas uq_ruc_empresas; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.empresas
    ADD CONSTRAINT uq_ruc_empresas UNIQUE (ruc);


--
-- Name: puntos_emision fk_ambiente_ptoemision; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.puntos_emision
    ADD CONSTRAINT fk_ambiente_ptoemision FOREIGN KEY (ambiente) REFERENCES public.cat_ambientes(codigo) NOT VALID;


--
-- Name: cab_facturas fk_ambientes; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_facturas
    ADD CONSTRAINT fk_ambientes FOREIGN KEY (ambiente) REFERENCES public.cat_ambientes(codigo);


--
-- Name: cab_guias_remision fk_ambientes; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_guias_remision
    ADD CONSTRAINT fk_ambientes FOREIGN KEY (ambiente) REFERENCES public.cat_ambientes(codigo);


--
-- Name: cab_liquidaciones fk_ambientes; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_liquidaciones
    ADD CONSTRAINT fk_ambientes FOREIGN KEY (ambiente) REFERENCES public.cat_ambientes(codigo);


--
-- Name: cab_notas_credito fk_ambientes; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_notas_credito
    ADD CONSTRAINT fk_ambientes FOREIGN KEY (ambiente) REFERENCES public.cat_ambientes(codigo);


--
-- Name: cab_notas_debito fk_ambientes; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_notas_debito
    ADD CONSTRAINT fk_ambientes FOREIGN KEY (ambiente) REFERENCES public.cat_ambientes(codigo);


--
-- Name: cab_retenciones fk_ambientes; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_retenciones
    ADD CONSTRAINT fk_ambientes FOREIGN KEY (ambiente) REFERENCES public.cat_ambientes(codigo);


--
-- Name: det_destinatarios_guia_rem fk_cabdestinatario; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.det_destinatarios_guia_rem
    ADD CONSTRAINT fk_cabdestinatario FOREIGN KEY (id_destinatario) REFERENCES public.destinatarios_guia_remision(id);


--
-- Name: det_facturas fk_cabfactura; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.det_facturas
    ADD CONSTRAINT fk_cabfactura FOREIGN KEY (id_factura) REFERENCES public.cab_facturas(id);


--
-- Name: det_liquidaciones fk_cabliquidacion; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.det_liquidaciones
    ADD CONSTRAINT fk_cabliquidacion FOREIGN KEY (id_liquidacion) REFERENCES public.cab_liquidaciones(id);


--
-- Name: cab_facturas fk_coddoc; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_facturas
    ADD CONSTRAINT fk_coddoc FOREIGN KEY (cod_doc) REFERENCES public.cat_tipo_comprobantes(codigo);


--
-- Name: cab_guias_remision fk_coddoc; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_guias_remision
    ADD CONSTRAINT fk_coddoc FOREIGN KEY (cod_doc) REFERENCES public.cat_tipo_comprobantes(codigo);


--
-- Name: cab_liquidaciones fk_coddoc; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_liquidaciones
    ADD CONSTRAINT fk_coddoc FOREIGN KEY (cod_doc) REFERENCES public.cat_tipo_comprobantes(codigo);


--
-- Name: cab_notas_credito fk_coddoc; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_notas_credito
    ADD CONSTRAINT fk_coddoc FOREIGN KEY (cod_doc) REFERENCES public.cat_tipo_comprobantes(codigo);


--
-- Name: cab_notas_debito fk_coddoc; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_notas_debito
    ADD CONSTRAINT fk_coddoc FOREIGN KEY (cod_doc) REFERENCES public.cat_tipo_comprobantes(codigo);


--
-- Name: cab_retenciones fk_coddoc; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_retenciones
    ADD CONSTRAINT fk_coddoc FOREIGN KEY (cod_doc) REFERENCES public.cat_tipo_comprobantes(codigo);


--
-- Name: impuestos_detalles_facturas fk_codigoimpuesto; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_detalles_facturas
    ADD CONSTRAINT fk_codigoimpuesto FOREIGN KEY (codigo) REFERENCES public.cat_impuestos(codigo) NOT VALID;


--
-- Name: impuestos_detalles_liquidaciones fk_codigoimpuesto; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_detalles_liquidaciones
    ADD CONSTRAINT fk_codigoimpuesto FOREIGN KEY (codigo) REFERENCES public.cat_impuestos(codigo);


--
-- Name: impuestos_detalles_notas_credito fk_codigoimpuesto; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_detalles_notas_credito
    ADD CONSTRAINT fk_codigoimpuesto FOREIGN KEY (codigo) REFERENCES public.cat_impuestos(codigo);


--
-- Name: retenciones_facturas fk_codigoretencion; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.retenciones_facturas
    ADD CONSTRAINT fk_codigoretencion FOREIGN KEY (codigo) REFERENCES public.cat_impuestos_retencion(codigo);


--
-- Name: impuestos_doc_sustento fk_codimpuestos; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_doc_sustento
    ADD CONSTRAINT fk_codimpuestos FOREIGN KEY (codigo) REFERENCES public.cat_impuestos(codigo) NOT VALID;


--
-- Name: detalles_adicionales_destinatarios_guia_rem fk_detalle; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.detalles_adicionales_destinatarios_guia_rem
    ADD CONSTRAINT fk_detalle FOREIGN KEY (id_detalle) REFERENCES public.det_destinatarios_guia_rem(id);


--
-- Name: detalles_adicionales_facturas fk_detalle; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.detalles_adicionales_facturas
    ADD CONSTRAINT fk_detalle FOREIGN KEY (id_detalle) REFERENCES public.det_facturas(id);


--
-- Name: detalles_adicionales_liquidaciones fk_detalle; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.detalles_adicionales_liquidaciones
    ADD CONSTRAINT fk_detalle FOREIGN KEY (id_detalle) REFERENCES public.det_liquidaciones(id);


--
-- Name: impuestos_detalles_facturas fk_detalle; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_detalles_facturas
    ADD CONSTRAINT fk_detalle FOREIGN KEY (id_detalle) REFERENCES public.det_facturas(id);


--
-- Name: impuestos_detalles_liquidaciones fk_detalle; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_detalles_liquidaciones
    ADD CONSTRAINT fk_detalle FOREIGN KEY (id_detalle) REFERENCES public.det_liquidaciones(id);


--
-- Name: impuestos_detalles_notas_credito fk_detalle_imp_notascred; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_detalles_notas_credito
    ADD CONSTRAINT fk_detalle_imp_notascred FOREIGN KEY (id_detalle) REFERENCES public.det_notas_credito(id);


--
-- Name: detalles_adicionales_notas_credito fk_detalle_nota_credito; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.detalles_adicionales_notas_credito
    ADD CONSTRAINT fk_detalle_nota_credito FOREIGN KEY (id_detalle) REFERENCES public.det_notas_credito(id);


--
-- Name: pagos_doc_sustento fk_doc_sustento; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.pagos_doc_sustento
    ADD CONSTRAINT fk_doc_sustento FOREIGN KEY (id_doc_sustento) REFERENCES public.docs_sustento_retenciones(id);


--
-- Name: retenciones_doc_sustento fk_doc_sustento; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.retenciones_doc_sustento
    ADD CONSTRAINT fk_doc_sustento FOREIGN KEY (id_doc_sustento) REFERENCES public.docs_sustento_retenciones(id);


--
-- Name: impuestos_doc_sustento fk_doc_sustentos; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_doc_sustento
    ADD CONSTRAINT fk_doc_sustentos FOREIGN KEY (id_doc_sustento) REFERENCES public.docs_sustento_retenciones(id) NOT VALID;


--
-- Name: docs_sustento_retenciones fk_doc_sutento_retencion; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.docs_sustento_retenciones
    ADD CONSTRAINT fk_doc_sutento_retencion FOREIGN KEY (id_retencion) REFERENCES public.cab_retenciones(id);


--
-- Name: cab_facturas fk_empresa; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_facturas
    ADD CONSTRAINT fk_empresa FOREIGN KEY (empresa) REFERENCES public.empresas(id);


--
-- Name: cab_guias_remision fk_empresa; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_guias_remision
    ADD CONSTRAINT fk_empresa FOREIGN KEY (empresa) REFERENCES public.empresas(id);


--
-- Name: cab_liquidaciones fk_empresa; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_liquidaciones
    ADD CONSTRAINT fk_empresa FOREIGN KEY (empresa) REFERENCES public.empresas(id);


--
-- Name: cab_notas_credito fk_empresa; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_notas_credito
    ADD CONSTRAINT fk_empresa FOREIGN KEY (empresa) REFERENCES public.empresas(id);


--
-- Name: cab_notas_debito fk_empresa; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_notas_debito
    ADD CONSTRAINT fk_empresa FOREIGN KEY (empresa) REFERENCES public.empresas(id);


--
-- Name: cab_retenciones fk_empresa; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_retenciones
    ADD CONSTRAINT fk_empresa FOREIGN KEY (empresa) REFERENCES public.empresas(id);


--
-- Name: establecimientos fk_empresa_establecimiento; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.establecimientos
    ADD CONSTRAINT fk_empresa_establecimiento FOREIGN KEY (id_empresa) REFERENCES public.empresas(id);


--
-- Name: puntos_emision fk_estab_ptoemision; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.puntos_emision
    ADD CONSTRAINT fk_estab_ptoemision FOREIGN KEY (id_establecimiento) REFERENCES public.establecimientos(id) NOT VALID;


--
-- Name: cab_facturas fk_establecimiento; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_facturas
    ADD CONSTRAINT fk_establecimiento FOREIGN KEY (empresa, estab) REFERENCES public.establecimientos(id_empresa, establecimiento);


--
-- Name: cab_guias_remision fk_establecimiento; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_guias_remision
    ADD CONSTRAINT fk_establecimiento FOREIGN KEY (empresa, estab) REFERENCES public.establecimientos(id_empresa, establecimiento);


--
-- Name: cab_liquidaciones fk_establecimiento; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_liquidaciones
    ADD CONSTRAINT fk_establecimiento FOREIGN KEY (empresa, estab) REFERENCES public.establecimientos(id_empresa, establecimiento);


--
-- Name: cab_notas_credito fk_establecimiento; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_notas_credito
    ADD CONSTRAINT fk_establecimiento FOREIGN KEY (empresa, estab) REFERENCES public.establecimientos(id_empresa, establecimiento);


--
-- Name: cab_notas_debito fk_establecimiento; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_notas_debito
    ADD CONSTRAINT fk_establecimiento FOREIGN KEY (empresa, estab) REFERENCES public.establecimientos(id_empresa, establecimiento);


--
-- Name: cab_retenciones fk_establecimiento; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_retenciones
    ADD CONSTRAINT fk_establecimiento FOREIGN KEY (empresa, estab) REFERENCES public.establecimientos(id_empresa, establecimiento);


--
-- Name: pagos_facturas fk_factura; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.pagos_facturas
    ADD CONSTRAINT fk_factura FOREIGN KEY (id_factura) REFERENCES public.cab_facturas(id) NOT VALID;


--
-- Name: retenciones_facturas fk_factura; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.retenciones_facturas
    ADD CONSTRAINT fk_factura FOREIGN KEY (id_factura) REFERENCES public.cab_facturas(id);


--
-- Name: info_adicional_facturas fk_facturas; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.info_adicional_facturas
    ADD CONSTRAINT fk_facturas FOREIGN KEY (id_factura) REFERENCES public.cab_facturas(id) NOT VALID;


--
-- Name: pagos_doc_sustento fk_formapago; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.pagos_doc_sustento
    ADD CONSTRAINT fk_formapago FOREIGN KEY (forma_pago) REFERENCES public.cat_formas_pago(codigo);


--
-- Name: pagos_facturas fk_formapago; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.pagos_facturas
    ADD CONSTRAINT fk_formapago FOREIGN KEY (forma_pago) REFERENCES public.cat_formas_pago(codigo) NOT VALID;


--
-- Name: pagos_liquidaciones fk_formapago; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.pagos_liquidaciones
    ADD CONSTRAINT fk_formapago FOREIGN KEY (forma_pago) REFERENCES public.cat_formas_pago(codigo);


--
-- Name: pagos_notas_debito fk_formapago_notadeb; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.pagos_notas_debito
    ADD CONSTRAINT fk_formapago_notadeb FOREIGN KEY (forma_pago) REFERENCES public.cat_formas_pago(codigo);


--
-- Name: destinatarios_guia_remision fk_guia_remision; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.destinatarios_guia_remision
    ADD CONSTRAINT fk_guia_remision FOREIGN KEY (id_guia_remision) REFERENCES public.cab_guias_remision(id);


--
-- Name: info_adicional_guias_remision fk_guias_remision; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.info_adicional_guias_remision
    ADD CONSTRAINT fk_guias_remision FOREIGN KEY (id_guia_remision) REFERENCES public.cab_guias_remision(id);


--
-- Name: pagos_liquidaciones fk_liquidacion; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.pagos_liquidaciones
    ADD CONSTRAINT fk_liquidacion FOREIGN KEY (id_liquidacion) REFERENCES public.cab_liquidaciones(id);


--
-- Name: info_adicional_liquidaciones fk_liquidaciones; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.info_adicional_liquidaciones
    ADD CONSTRAINT fk_liquidaciones FOREIGN KEY (id_liquidacion) REFERENCES public.cab_liquidaciones(id);


--
-- Name: det_notas_credito fk_nota_debito; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.det_notas_credito
    ADD CONSTRAINT fk_nota_debito FOREIGN KEY (id_nota_credito) REFERENCES public.cab_notas_credito(id);


--
-- Name: pagos_notas_debito fk_nota_debito; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.pagos_notas_debito
    ADD CONSTRAINT fk_nota_debito FOREIGN KEY (id_nota_debito) REFERENCES public.cab_notas_debito(id);


--
-- Name: impuestos_notas_debito fk_nota_debito_impuestos; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_notas_debito
    ADD CONSTRAINT fk_nota_debito_impuestos FOREIGN KEY (id_nota_debito) REFERENCES public.cab_notas_debito(id);


--
-- Name: motivos_nota_debito fk_nota_debito_motivos; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.motivos_nota_debito
    ADD CONSTRAINT fk_nota_debito_motivos FOREIGN KEY (id_nota_debito) REFERENCES public.cab_notas_debito(id);


--
-- Name: info_adicional_notas_credito fk_notas_credito; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.info_adicional_notas_credito
    ADD CONSTRAINT fk_notas_credito FOREIGN KEY (id_nota_credito) REFERENCES public.cab_notas_credito(id);


--
-- Name: info_adicional_notas_debito fk_notas_debito_infoad; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.info_adicional_notas_debito
    ADD CONSTRAINT fk_notas_debito_infoad FOREIGN KEY (id_nota_debito) REFERENCES public.cab_notas_debito(id);


--
-- Name: impuestos_reembolsos_doc_sustento fk_reembolso_impuestos; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_reembolsos_doc_sustento
    ADD CONSTRAINT fk_reembolso_impuestos FOREIGN KEY (id_reembolso_doc_sus) REFERENCES public.reembolsos_doc_sustento(id);


--
-- Name: impuestos_reembolsos_liquidaciones fk_reembolso_impuestos; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.impuestos_reembolsos_liquidaciones
    ADD CONSTRAINT fk_reembolso_impuestos FOREIGN KEY (id_reembolso_liq) REFERENCES public.reembolsos_liquidaciones(id);


--
-- Name: reembolsos_doc_sustento fk_reembolsos_doc_sus; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reembolsos_doc_sustento
    ADD CONSTRAINT fk_reembolsos_doc_sus FOREIGN KEY (id_doc_sustento) REFERENCES public.docs_sustento_retenciones(id);


--
-- Name: reembolsos_liquidaciones fk_reembolsos_liq; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reembolsos_liquidaciones
    ADD CONSTRAINT fk_reembolsos_liq FOREIGN KEY (id_liquidacion) REFERENCES public.cab_liquidaciones(id);


--
-- Name: retenciones_doc_sustento fk_retencion; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.retenciones_doc_sustento
    ADD CONSTRAINT fk_retencion FOREIGN KEY (codigo) REFERENCES public.cat_impuestos_retencion(codigo);


--
-- Name: info_adicional_retenciones fk_retenciones_infoad; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.info_adicional_retenciones
    ADD CONSTRAINT fk_retenciones_infoad FOREIGN KEY (id_retencion) REFERENCES public.cab_retenciones(id);


--
-- Name: cab_facturas fk_tipoemision; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_facturas
    ADD CONSTRAINT fk_tipoemision FOREIGN KEY (tipo_emision) REFERENCES public.cat_tipo_emision(codigo);


--
-- Name: cab_guias_remision fk_tipoemision; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_guias_remision
    ADD CONSTRAINT fk_tipoemision FOREIGN KEY (tipo_emision) REFERENCES public.cat_tipo_emision(codigo);


--
-- Name: cab_liquidaciones fk_tipoemision; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_liquidaciones
    ADD CONSTRAINT fk_tipoemision FOREIGN KEY (tipo_emision) REFERENCES public.cat_tipo_emision(codigo);


--
-- Name: cab_notas_credito fk_tipoemision; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_notas_credito
    ADD CONSTRAINT fk_tipoemision FOREIGN KEY (tipo_emision) REFERENCES public.cat_tipo_emision(codigo);


--
-- Name: cab_notas_debito fk_tipoemision; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_notas_debito
    ADD CONSTRAINT fk_tipoemision FOREIGN KEY (tipo_emision) REFERENCES public.cat_tipo_emision(codigo);


--
-- Name: cab_retenciones fk_tipoemision; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_retenciones
    ADD CONSTRAINT fk_tipoemision FOREIGN KEY (tipo_emision) REFERENCES public.cat_tipo_emision(codigo);


--
-- Name: cab_facturas fk_tipoidcomprador; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_facturas
    ADD CONSTRAINT fk_tipoidcomprador FOREIGN KEY (tipo_id_comprador) REFERENCES public.cat_tipo_identificacion(codigo) NOT VALID;


--
-- Name: cab_notas_credito fk_tipoidcomprador; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_notas_credito
    ADD CONSTRAINT fk_tipoidcomprador FOREIGN KEY (tipo_id_comprador) REFERENCES public.cat_tipo_identificacion(codigo);


--
-- Name: cab_notas_debito fk_tipoidcomprador; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_notas_debito
    ADD CONSTRAINT fk_tipoidcomprador FOREIGN KEY (tipo_id_comprador) REFERENCES public.cat_tipo_identificacion(codigo);


--
-- Name: cab_liquidaciones fk_tipoidproveedor; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_liquidaciones
    ADD CONSTRAINT fk_tipoidproveedor FOREIGN KEY (tipo_id_proveedor) REFERENCES public.cat_tipo_identificacion(codigo);


--
-- Name: cab_retenciones fk_tipoidsujeto_retenido; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_retenciones
    ADD CONSTRAINT fk_tipoidsujeto_retenido FOREIGN KEY (tipo_id_sujeto_retenido) REFERENCES public.cat_tipo_identificacion(codigo);


--
-- Name: cab_guias_remision fk_tipoidtransportista; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cab_guias_remision
    ADD CONSTRAINT fk_tipoidtransportista FOREIGN KEY (tipo_id_transportista) REFERENCES public.cat_tipo_identificacion(codigo);


--
-- Name: logs; Type: TABLE; Schema: public; Owner: -
-- Registro de actividad y trazabilidad de la emision (ver docs/emision-y-logs.md).
--

CREATE TABLE public.logs (
    id bigint NOT NULL,
    tipo character varying(100) NOT NULL,
    fecha timestamp without time zone NOT NULL,
    mensaje text NOT NULL,
    modulo character varying(300) NOT NULL,
    funcion character varying(500),
    traceback text,
    evento character varying(150),
    clave_acceso character varying(49),
    id_empresa bigint,
    referencia character varying(100),
    contexto jsonb
);

CREATE SEQUENCE public.logs_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

ALTER SEQUENCE public.logs_id_seq OWNED BY public.logs.id;

ALTER TABLE ONLY public.logs ALTER COLUMN id SET DEFAULT nextval('public.logs_id_seq'::regclass);

ALTER TABLE ONLY public.logs
    ADD CONSTRAINT logs_pkey PRIMARY KEY (id);

CREATE INDEX ix_logs_clave_acceso ON public.logs USING btree (clave_acceso) WHERE (clave_acceso IS NOT NULL);
CREATE INDEX ix_logs_fecha ON public.logs USING btree (fecha DESC);
CREATE INDEX ix_logs_tipo_fecha ON public.logs USING btree (tipo, fecha DESC);
CREATE INDEX ix_logs_referencia ON public.logs USING btree (referencia) WHERE (referencia IS NOT NULL);
CREATE INDEX ix_logs_empresa_fecha ON public.logs USING btree (id_empresa, fecha DESC) WHERE (id_empresa IS NOT NULL);

--
-- PostgreSQL database dump complete
--


