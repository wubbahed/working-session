import { createFileRoute } from "@tanstack/react-router";
import { SampleDataPage } from "../pages/SampleDataPage";

export const Route = createFileRoute("/sample-data")({
  component: SampleDataPage,
});
