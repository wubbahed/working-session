import { createFileRoute } from "@tanstack/react-router";
import { SampleRunnerPage } from "../pages/SampleRunnerPage";

export const Route = createFileRoute("/sample-runner")({
  component: SampleRunnerPage,
});
