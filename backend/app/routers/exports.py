"""Exports pour l'entreprise : ses offres et les candidatures reçues. Format : csv ou xlsx."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db
from ..export_rules import ODS_MIME, to_csv_bytes, to_ods_bytes, to_xlsx_bytes, to_yaml_bytes
from ..security import require_role

router = APIRouter(prefix="/export", tags=["Exports"])

OFFER_HEADERS = ["Titre", "Type", "Lieu", "Compétences", "Date limite", "Active", "Candidatures", "Vues"]
APP_HEADERS = ["Candidat", "Formation", "Offre", "Statut", "Compatibilité (%)", "Date de candidature"]


def _date(value) -> str:
    return value.strftime("%d/%m/%Y") if isinstance(value, datetime) else ""


def _respond(headers, rows, name: str, fmt: str, sheet: str) -> Response:
    if fmt == "csv":
        return Response(content=to_csv_bytes(headers, rows), media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="{name}.csv"', "Cache-Control": "no-store"})
    if fmt == "xlsx":
        return Response(content=to_xlsx_bytes(headers, rows, sheet),
                        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": f'attachment; filename="{name}.xlsx"', "Cache-Control": "no-store"})
    if fmt == "ods":
        return Response(content=to_ods_bytes(headers, rows, sheet), media_type=ODS_MIME,
                        headers={"Content-Disposition": f'attachment; filename="{name}.ods"', "Cache-Control": "no-store"})
    if fmt == "yaml":
        try:
            content = to_yaml_bytes(headers, rows)
        except ValueError as exc:
            raise HTTPException(503, str(exc))
        return Response(content=content, media_type="application/x-yaml; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="{name}.yaml"', "Cache-Control": "no-store"})
    raise HTTPException(400, "Format inconnu : csv, xlsx, ods ou yaml")


@router.get("/offers")
def export_offers(format: str = "csv", user: models.User = Depends(require_role(models.Role.company)),
                  db: Session = Depends(get_db)):
    from ..audit import audit
    audit(user.id, "export_offres", format)
    offers = db.query(models.JobOffer).filter_by(company_id=user.company.id).order_by(models.JobOffer.id).all()
    rows = [[o.title, o.offer_type.value if hasattr(o.offer_type, "value") else o.offer_type, o.location or "",
             o.required_skills or "", _date(o.deadline), "oui" if o.is_active else "non",
             len(o.applications), len(o.views)] for o in offers]
    return _respond(OFFER_HEADERS, rows, "offres", format, "Offres")


@router.get("/applications")
def export_applications(format: str = "csv", user: models.User = Depends(require_role(models.Role.company)),
                        db: Session = Depends(get_db)):
    from ..audit import audit
    audit(user.id, "export_candidatures", format)
    apps = (db.query(models.Application).join(models.JobOffer)
            .filter(models.JobOffer.company_id == user.company.id)
            .order_by(models.Application.id).all())
    rows = []
    for a in apps:
        status = a.status.value if hasattr(a.status, "value") else a.status
        rows.append([
            f"{a.candidate.first_name} {a.candidate.last_name}".strip(),
            a.candidate.school or a.candidate.education or "",
            a.offer.title,
            status,
            round(a.match_score or 0),
            _date(a.created_at),
        ])
    return _respond(APP_HEADERS, rows, "candidatures", format, "Candidatures")
