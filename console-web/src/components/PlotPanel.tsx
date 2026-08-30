import createPlotlyComponent from "react-plotly.js/factory";
import Plotly from "plotly.js-dist-min";
import type { PlotlyFigure } from "../console/types";

const Plot = createPlotlyComponent(Plotly);

export function PlotPanel({
  figure,
  className,
  testId,
}: {
  figure: PlotlyFigure;
  className?: string;
  testId?: string;
}) {
  return (
    <div className={className} data-testid={testId ?? "plotly-chart"}>
      <Plot
        data={figure.data as never}
        layout={figure.layout as never}
        config={{ displayModeBar: false, responsive: true, ...(figure.config ?? {}) }}
        useResizeHandler
        style={{ width: "100%", height: "100%" }}
      />
    </div>
  );
}
