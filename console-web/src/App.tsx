import { Navigate, Route, Routes } from "react-router-dom";
import { Chrome } from "./components/Chrome";
import { GenomeBrowser } from "./screens/GenomeBrowser";
import { Scoreboard } from "./screens/Scoreboard";
import { SimStream } from "./screens/SimStream";
import { VerdictFeed } from "./screens/VerdictFeed";

export default function App() {
  return (
    <Routes>
      <Route element={<Chrome />}>
        <Route index element={<Scoreboard />} />
        <Route path="verdicts" element={<VerdictFeed />} />
        <Route path="genome" element={<GenomeBrowser />} />
        <Route path="sim" element={<SimStream />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
