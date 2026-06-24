from __future__ import annotations

from dataclasses import dataclass, field

from curve_viewer.core.curve_config import PlotViewConfig
from curve_viewer.core.data_source import CurveDataSource


@dataclass
class CurveViewerSession:
    data_sources: dict[str, CurveDataSource] = field(default_factory=dict)
    views: dict[str, PlotViewConfig] = field(default_factory=dict)
    active_view_id: str | None = None

    def add_data_source(self, data_source: CurveDataSource) -> None:
        self.data_sources[data_source.source_id] = data_source

    def get_data_source(self, source_id: str) -> CurveDataSource | None:
        return self.data_sources.get(source_id)

    def add_view(self, view: PlotViewConfig, make_active: bool = True) -> None:
        self.views[view.view_id] = view
        if make_active:
            self.active_view_id = view.view_id

    def get_active_view(self) -> PlotViewConfig | None:
        if not self.active_view_id:
            return None
        return self.views.get(self.active_view_id)

    def clear(self) -> None:
        self.data_sources.clear()
        self.views.clear()
        self.active_view_id = None
