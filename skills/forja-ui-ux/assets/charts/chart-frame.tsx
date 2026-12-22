"use client";

import { useId, useSyncExternalStore, type ReactNode } from "react";
import { Chart, type ChartOptions } from "@highcharts/react";
import { Accessibility } from "@highcharts/react/modules/Accessibility";

const QUERY = "(prefers-reduced-motion: reduce)";

function useReducedMotion() {
  return useSyncExternalStore(
    (notify) => {
      const media = window.matchMedia(QUERY);
      media.addEventListener("change", notify);
      return () => media.removeEventListener("change", notify);
    },
    () => window.matchMedia(QUERY).matches,
    () => true,
  );
}

export interface ChartFrameProps {
  title: string;
  /** La conclusión en una frase; también la leen los lectores de pantalla. */
  summary: string;
  height?: number;
  status?: "ready" | "loading" | "empty" | "error";
  /** Contenido para loading, empty o error: usa Skeleton y EmptyState del sistema. */
  fallback?: ReactNode;
  options?: ChartOptions;
  /** Series, ejes y tooltip de @highcharts/react, como hijos directos. */
  children?: ReactNode;
}

export function ChartFrame({
  title,
  summary,
  height = 320,
  status = "ready",
  fallback,
  options,
  children,
}: ChartFrameProps) {
  const id = useId();
  const reducedMotion = useReducedMotion();

  const base: ChartOptions = {
    ...options,
    // El título visible es el del marco; injectCSS: false deja mandar a los tokens.
    title: { text: undefined },
    palette: { ...options?.palette, injectCSS: false },
    chart: {
      ...options?.chart,
      height,
      animation: reducedMotion ? false : options?.chart?.animation,
      style: { fontFamily: "inherit", ...options?.chart?.style },
    },
    plotOptions: {
      ...options?.plotOptions,
      series: {
        ...options?.plotOptions?.series,
        ...(reducedMotion ? { animation: false } : {}),
      },
    },
  };

  return (
    <figure aria-labelledby={`${id}-title`} aria-describedby={`${id}-summary`}>
      <figcaption>
        <h3 id={`${id}-title`}>{title}</h3>
        <p id={`${id}-summary`}>{summary}</p>
      </figcaption>
      <div style={{ minHeight: height }} aria-busy={status === "loading"}>
        {status === "ready" ? (
          <Chart options={base}>
            <Accessibility description={summary} />
            {children}
          </Chart>
        ) : (
          fallback
        )}
      </div>
    </figure>
  );
}
