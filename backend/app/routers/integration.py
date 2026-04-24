from fastapi import APIRouter, HTTPException, status

router = APIRouter()


@router.post("/loan-history", status_code=status.HTTP_501_NOT_IMPLEMENTED)
def loan_history() -> None:
    raise HTTPException(501, "not implemented")


@router.post("/gambling-risk", status_code=status.HTTP_501_NOT_IMPLEMENTED)
def gambling_risk() -> None:
    raise HTTPException(501, "not implemented")


@router.post("/kwsp-epf", status_code=status.HTTP_501_NOT_IMPLEMENTED)
def kwsp_epf() -> None:
    raise HTTPException(501, "not implemented")
