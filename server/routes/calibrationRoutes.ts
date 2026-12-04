import { Router, Request, Response } from "express";
import { spawn } from "child_process";
import path from "path";
import fs from "fs";
import { readCalibrationLog, getDefaultCalibrationLogPath } from "../../src/utils/calibrationLog.js";

/**
 * Calibration Log & Scorecard Auditor Express Router (`server/routes/calibrationRoutes.ts`)
 * Routes:
 *   - GET /api/calibration-log        (CSV download or ?format=json)
 *   - GET /api/calibration-log/audit  (Live or ?offline=true empirical scorecard via calibration_auditor.py)
 */
export function createCalibrationRouter(): Router {
  const router = Router();

  router.get("/api/calibration-log", (req: Request, res: Response) => {
    try {
      const { csv, entries } = readCalibrationLog();
      if (String(req.query.format || "").toLowerCase() === "json") {
        res.json({ count: entries.length, entries });
        return;
      }
      res.setHeader("Content-disposition", 'attachment; filename="decision_calibration_log.csv"');
      res.setHeader("Content-type", "text/csv; charset=utf-8");
      res.send(csv);
    } catch (err: any) {
      res.status(500).json({ error: err?.message || "Failed to read calibration log." });
    }
  });

  router.get("/api/calibration-log/audit", (req: Request, res: Response) => {
    const scriptPath = path.resolve(process.cwd(), "scripts", "calibration_auditor.py");
    if (!fs.existsSync(scriptPath)) {
      res.status(500).json({ error: `Calibration auditor script not found at ${scriptPath}` });
      return;
    }

    const offline = String(req.query.offline || "").toLowerCase() === "true";
    const format = String(req.query.format || "json").toLowerCase() === "markdown" ? "markdown" : "json";
    const pythonCmd = process.platform === "win32" ? "python" : "python3";

    const args = [
      scriptPath,
      "--csv", getDefaultCalibrationLogPath(),
      "--format", format,
    ];
    if (offline) {
      args.push("--offline");
    }

    const child = spawn(pythonCmd, args, {
      cwd: process.cwd(),
      stdio: ["ignore", "pipe", "pipe"],
    });

    let stdout = "";
    let stderr = "";
    child.stdout.on("data", chunk => { stdout += chunk.toString("utf-8"); });
    child.stderr.on("data", chunk => { stderr += chunk.toString("utf-8"); });

    child.on("close", code => {
      if (code !== 0) {
        res.status(500).json({ error: stderr || stdout || `Calibration auditor exited with code ${code}` });
        return;
      }
      if (format === "markdown") {
        res.setHeader("Content-type", "text/markdown; charset=utf-8");
        res.send(stdout);
        return;
      }
      try {
        res.json(JSON.parse(stdout));
      } catch (err: any) {
        res.status(500).json({ error: `Failed to parse calibration audit JSON: ${err?.message}` });
      }
    });

    child.on("error", err => {
      res.status(500).json({ error: `Failed to launch calibration auditor: ${err.message}` });
    });
  });

  return router;
}
