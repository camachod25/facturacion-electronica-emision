"""Los RIDE se generan en segundo plano: en el correo de los emitidos (o encolado si no hay correo) y en el
recorrido del historico."""
from __future__ import annotations

import base64
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from src.application.emision.dtos.factura.create_xml_factura_dto import CreateXMLFacturasInput
from src.application.emision.dtos.factura.receive_facturas_dto import ReceiveDocumentosInput
from src.application.emision.services.ride_builder import RideBuilder
from src.application.rides.ports.cola_rides import ColaRides
from src.application.rides.ports.xmls_para_ride_repository import XmlParaRide
from src.application.rides.use_cases.generar_rides_historicos import GenerarRidesHistoricosUseCase
from src.domain.errors.domain_errors import DomainValidationError
from src.infrastructure.persistence.in_memory.in_memory_xmls_para_ride_repository import (
    InMemoryXmlsParaRideRepository,
)
from src.infrastructure.tasks.celery_cola_rides import CeleryColaRides
from tests.helpers.emision_fixtures import Emision, FakeFileStorage, factura_payload
from tests.helpers.emision_tipos import scope_de
from tests.unit.application.test_factura_sin_correo import MailFalso


class ColaFalsa(ColaRides):
    def __init__(self) -> None:
        self.encolados: list[tuple[str, str | None, str]] = []

    def encolar(self, ruta_xml: str, logo: str | None, clave_acceso: str) -> None:
        self.encolados.append((ruta_xml, logo, clave_acceso))


class RideContado(RideBuilder):
    def __init__(self, file_storage, fallar_en: tuple[str, ...] = ()) -> None:
        super().__init__(file_storage=file_storage, pdf_renderer=None)
        self.armados: list[str] = []
        self.fallar_en = fallar_en

    def build(self, xml_b64, logo, clave_acceso) -> str:
        if clave_acceso in self.fallar_en:
            raise ValueError("XML roto")
        self.armados.append(clave_acceso)
        return base64.b64encode(b"%PDF-falso").decode()


def _xml(storage: FakeFileStorage, ruta: str) -> None:
    storage.save_file(base64.b64encode(b"<autorizacion/>").decode(), ruta, "application/xml")


# ---------------------------------------------------------------- historico


@pytest.mark.unit
class TestHistorico:
    def _preparar(self, n: int, fallar_en: tuple[str, ...] = ()):
        storage = FakeFileStorage()
        repo = InMemoryXmlsParaRideRepository()
        for i in range(1, n + 1):
            ruta = f"/facturas/r/{i}.xml"
            _xml(storage, ruta)
            repo.agregar("facturas", XmlParaRide(id=i, ruta_xml=ruta, clave_acceso=str(i), logo=None))
        ride = RideContado(storage, fallar_en)
        return storage, ride, GenerarRidesHistoricosUseCase(xmls=repo, ride_builder=ride)

    def test_genera_por_lotes_y_avisa_cuando_termina(self) -> None:
        storage, ride, uc = self._preparar(5)

        primero = uc.execute("facturas", 0, limite=3)
        assert (primero.revisados, primero.generados, primero.ultimo_id) == (3, 3, 3)
        assert not primero.terminado

        segundo = uc.execute("facturas", primero.ultimo_id, limite=3)
        assert (segundo.revisados, segundo.generados) == (2, 2)
        assert segundo.terminado
        assert all(storage.download_file(f"/facturas/r/{i}.pdf") for i in range(1, 6))

    def test_salta_los_que_ya_tienen_ride_y_se_puede_repetir(self) -> None:
        _, ride, uc = self._preparar(3)
        uc.execute("facturas", 0, limite=10)

        otra_vez = uc.execute("facturas", 0, limite=10)

        assert otra_vez.generados == 0
        assert ride.armados == ["1", "2", "3"]

    def test_un_xml_roto_no_detiene_el_lote(self) -> None:
        _, _, uc = self._preparar(3, fallar_en=("2",))

        salida = uc.execute("facturas", 0, limite=10)

        assert salida.generados == 2
        assert [e["clave_acceso"] for e in salida.errores] == ["2"]

    def test_con_desde_solo_revisa_los_guardados_desde_esa_fecha(self) -> None:
        storage = FakeFileStorage()
        repo = InMemoryXmlsParaRideRepository()
        hoy = datetime(2026, 12, 1, 10, 0)
        for i, fecha in ((1, hoy - timedelta(days=10)), (2, None), (3, hoy - timedelta(days=1)), (4, hoy)):
            _xml(storage, f"/facturas/r/{i}.xml")
            repo.agregar("facturas", XmlParaRide(i, f"/facturas/r/{i}.xml", str(i), None, fecha))
        ride = RideContado(storage)
        uc = GenerarRidesHistoricosUseCase(xmls=repo, ride_builder=ride)

        salida = uc.execute("facturas", 0, limite=10, desde=hoy - timedelta(days=3))

        assert (salida.revisados, salida.generados, salida.terminado) == (2, 2, True)
        assert ride.armados == ["3", "4"]

    def test_origen_desconocido(self) -> None:
        _, _, uc = self._preparar(0)
        with pytest.raises(DomainValidationError):
            uc.execute("otra_cosa")


# ---------------------------------------------------------------- emitidos


def _factura_autorizada(correo: str | None) -> tuple[Emision, str, ColaFalsa]:
    em = Emision(mail_sender=MailFalso())
    em.ride_builder = em.services.send_email.archivos.ride_builder = RideContado(em.storage)
    cola = ColaFalsa()
    em.services.send_email.cola_rides = cola
    r = em.receive.execute(ReceiveDocumentosInput(scope_de(em), [factura_payload(correo_comprador=correo)]))
    assert r.value.processed == 1, r.value.errors
    clave = em.repo.listar_por_estado(em.id_empresa)[0].clave_acceso.valor
    em.create_xml.execute(CreateXMLFacturasInput(scope_de(em), "clave"))
    em.send_sri.execute(scope_de(em))
    em.authorize.execute(scope_de(em))
    return em, clave, cola


@pytest.mark.unit
class TestEmitidos:
    def test_con_correo_el_pdf_del_correo_queda_guardado_y_no_se_encola(self) -> None:
        em, clave, cola = _factura_autorizada("maria@example.com")

        r = em.services.send_email.execute(scope_de(em), clave_acceso=clave)

        assert r.is_success and r.value.processed == 1
        doc = em.repo.obtener(clave_acceso=clave)
        assert em.storage.download_file(RideBuilder.ruta_ride(doc.xml_autorizado)) is not None
        assert cola.encolados == []

    def test_sin_correo_no_se_envia_pero_el_ride_se_encola(self) -> None:
        em, clave, cola = _factura_autorizada(None)

        r = em.services.send_email.execute(scope_de(em), clave_acceso=clave, requerir_documentos=False)

        assert r.is_success and r.value.processed == 0
        doc = em.repo.obtener(clave_acceso=clave)
        assert [(ruta, c) for ruta, _logo, c in cola.encolados] == [(doc.xml_autorizado, clave)]


# ---------------------------------------------------------------- cola celery


@pytest.mark.unit
def test_la_cola_celery_no_rompe_si_no_hay_broker(monkeypatch: pytest.MonkeyPatch) -> None:
    from src.infrastructure.tasks import celery_app as modulo

    def _sin_broker(*_a, **_k):
        raise ConnectionError("redis caido")

    monkeypatch.setattr(modulo.celery_app, "send_task", _sin_broker)
    CeleryColaRides().encolar("/x.xml", None, "123")  # no lanza


# ---------------------------------------------------------------- repaso periodico


@pytest.mark.unit
class TestRepasoPeriodico:
    def test_esta_programado_cada_3_horas_en_la_cola_rides(self) -> None:
        from src.infrastructure.tasks.celery_app import celery_app

        programada = celery_app.conf.beat_schedule["repasar-rides-recientes"]
        assert programada["task"] == "rides.repasar_recientes"
        assert programada["schedule"].hour == {0, 3, 6, 9, 12, 15, 18, 21}
        assert programada["schedule"].minute == {45}
        assert celery_app.conf.task_routes["rides.repasar_recientes"] == {"queue": "rides"}

    def test_encola_un_recorrido_por_origen_desde_hace_n_dias(self, monkeypatch: pytest.MonkeyPatch) -> None:
        from src.application.rides.ports.xmls_para_ride_repository import ORIGENES
        from src.infrastructure.tasks import rides_task as modulo

        encolados: list[tuple] = []
        monkeypatch.setattr(modulo, "get_config", lambda: SimpleNamespace(rides_repaso_dias=3))
        monkeypatch.setattr(modulo.generar_rides_historicos_lote_task, "delay", lambda *a: encolados.append(a))

        antes = datetime.now()
        salida = modulo.repasar_rides_recientes_task.run()

        assert [origen for origen, _id, _desde in encolados] == list(ORIGENES)
        desde = datetime.fromisoformat(salida["desde"])
        assert antes - timedelta(days=3, seconds=2) <= desde <= datetime.now() - timedelta(days=3)
        assert all(d == salida["desde"] and i == 0 for _o, i, d in encolados)

    def test_el_lote_filtra_por_fecha_y_la_pasa_al_siguiente(self, monkeypatch: pytest.MonkeyPatch) -> None:
        from src.infrastructure.tasks import rides_task as modulo

        storage = FakeFileStorage()
        repo = InMemoryXmlsParaRideRepository()
        hoy = datetime.now()
        for i in range(1, 4):
            fecha = hoy - timedelta(days=10) if i == 1 else hoy
            _xml(storage, f"/facturas/r/{i}.xml")
            repo.agregar("facturas", XmlParaRide(i, f"/facturas/r/{i}.xml", str(i), None, fecha))
        uc = GenerarRidesHistoricosUseCase(xmls=repo, ride_builder=RideContado(storage))
        monkeypatch.setattr(modulo, "container", SimpleNamespace(generar_rides_historicos_use_case=uc))
        monkeypatch.setattr(modulo, "_TAMANO_LOTE", 1)
        siguientes: list[tuple] = []
        monkeypatch.setattr(modulo.generar_rides_historicos_lote_task, "delay", lambda *a: siguientes.append(a))
        desde = (hoy - timedelta(days=3)).isoformat(timespec="seconds")

        salida = modulo.generar_rides_historicos_lote_task.run("facturas", 0, desde)

        assert (salida["revisados"], salida["generados"], salida["hasta_id"]) == (1, 1, 2)
        assert siguientes == [("facturas", 2, desde)]
