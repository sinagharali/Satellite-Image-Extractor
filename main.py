from fastapi import FastAPI

from api.tiles import router as tiles_router

app = FastAPI(title="Satellite Tile Downloader")

app.include_router(tiles_router)
