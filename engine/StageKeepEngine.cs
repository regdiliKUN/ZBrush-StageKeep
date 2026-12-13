// StageKeepEngine - helper for the ZBrush "StageKeep" plugin.
//
// ZBrush writes <base>/job.txt (key=value lines, UTF-8) and runs this program.
// Inputs (same SubTool, same topology, exported by the plugin):
//     <base>/cur/<name>.obj     the pose the user was looking at (before the topology change)
//     <base>/home/<name>.obj    Home Stage
//     <base>/target/<name>.obj  Target Stage
//     <base>/weld/<name>.obj    the new mesh after Mirror And Weld (or any topology change),
//                               still in the "cur" pose
// Outputs:
//     <base>/outH/<name>.obj    new mesh moved to the Home pose
//     <base>/outT/<name>.obj    new mesh moved to the Target pose
//     <base>/report.txt         first line:  SK_OK <flag> <pose>  flag 0 = pure move/rotate/scale,
//                                                           1 = stages also deform the shape
//                                            pose H/T/N = cur is the Home / Target / no stage
//                                            SK_ER <CODE>
// mode=which: only the pose (needs cur/home/target, no weld)
// mode=mid: is the open seam of home/<name>.obj on a center plane (see Mid)
// mode=prep: create the working folders
// mode=repose / verify: the New Target buttons (see Repose); sub=rp/ moves cur/home/target there
// Each stage is fitted as  y = s*R*x + t  (rotation + uniform scale + translation, Horn's
// quaternion method) from cur to home and from cur to target, then applied to the new mesh.
//
// Build: csc /nologo /optimize /out:StageKeepEngine.exe StageKeepEngine.cs
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;

static class StageKeepEngine
{
    static readonly CultureInfo IC = CultureInfo.InvariantCulture;

    class SKError : Exception { public SKError(string code) : base(code) { } }

    static int Main(string[] args)
    {
        string bas = args.Length > 0 ? args[0] : "C:/ZBStageKeep";
        string report = Path.Combine(bas, "report.txt");
        try { if (File.Exists(report)) File.Delete(report); } catch { }
        string result;
        try
        {
            result = Run(bas);
        }
        catch (SKError e)
        {
            result = "SK_ER " + e.Message;
        }
        catch (Exception e)
        {
            result = "SK_ER CRASH";
            try { File.WriteAllText(Path.Combine(bas, "error.txt"), e.ToString()); } catch { }
        }
        // LF line ends, ASCII only: ZScript reads the first line
        File.WriteAllText(report, result + "\n", new UTF8Encoding(false));
        return 0;
    }

    static Dictionary<string, string> ReadJob(string path)
    {
        var job = new Dictionary<string, string>();
        if (!File.Exists(path)) throw new SKError("NOJOB");
        foreach (var raw in File.ReadAllLines(path, new UTF8Encoding(false)))
        {
            string line = raw.Trim('\0', ' ', '\r', '\n', '\t');
            int k = line.IndexOf('=');
            if (k > 0) job[line.Substring(0, k).Trim().ToLowerInvariant()] = line.Substring(k + 1).Trim();
        }
        return job;
    }

    static string Run(string bas)
    {
        var job = ReadJob(Path.Combine(bas, "job.txt"));
        string name;
        if (!job.TryGetValue("name", out name) || name.Length == 0) throw new SKError("NOJOB");
        string file = name + ".obj";

        string mode;
        if (!job.TryGetValue("mode", out mode)) mode = "apply";
        // sub = "" for Remember/Restore and the weld, "rp/" for the New Target buttons
        string sub;
        if (!job.TryGetValue("sub", out sub)) sub = "";
        if (mode == "prep") return Prep(bas);
        if (mode == "label") return Label(bas, file);
        if (mode == "mid") return Mid(Path.Combine(bas, "home", file));
        if (mode == "repose") return Repose(bas, file);
        if (mode == "verify") return Verify(bas, file);

        var cur = ReadVerts(Path.Combine(bas, sub + "cur", file), "NOCUR");
        var home = ReadVerts(Path.Combine(bas, sub + "home", file), "NOHOME");
        var targ = ReadVerts(Path.Combine(bas, sub + "target", file), "NOTARGET");
        if (cur.Count == 0 || cur.Count != home.Count || cur.Count != targ.Count) throw new SKError("COUNT");

        double diag = Diag(cur);
        if (diag <= 0) throw new SKError("EMPTY");

        // which stored stage the user's pose is (ZBrush remembers the last stage it went to
        // and Switch Stage moves relative to it, so the plugin must end on the same one)
        double dH = MaxDist(cur, home), dT = MaxDist(cur, targ), tol = diag * 1e-4;
        string pose = (dH <= tol && dH <= dT) ? "H" : (dT <= tol ? "T" : "N");
        if (mode == "which") return "SK_OK 0 " + pose;

        string weldPath = Path.Combine(bas, "weld", file);
        if (!File.Exists(weldPath)) throw new SKError("NOWELD");

        double errH, errT;
        Sim simH = Fit(cur, home, out errH);
        Sim simT = Fit(cur, targ, out errT);
        int deformed = (Math.Max(errH, errT) > diag * 1e-3) ? 1 : 0;

        Directory.CreateDirectory(Path.Combine(bas, "outH"));
        Directory.CreateDirectory(Path.Combine(bas, "outT"));
        WriteMoved(weldPath, Path.Combine(bas, "outH", file), simH);
        WriteMoved(weldPath, Path.Combine(bas, "outT", file), simT);

        File.WriteAllText(Path.Combine(bas, "last_fit.txt"),
            string.Format(IC, "name={0}\nverts={1}\ndiag={2}\nerrHome={3}\nerrTarget={4}\nscaleHome={5}\nscaleTarget={6}\n",
                name, cur.Count, diag, errH, errT, simH.S, simT.S), new UTF8Encoding(false));
        return "SK_OK " + deformed + " " + pose;
    }

    // mode=prep. ZBrush cannot create folders and its OBJ export fails into a missing one.
    static readonly string[] Dirs = {
        "cur", "home", "target", "weld", "outH", "outT", "other", "probe",
        "rp/cur", "rp/home", "rp/target", "rp/new", "rp/vn", "rp/vh", "rp/t0", "rp/t1", "rp/t2", "rp/done" };

    static string Prep(string bas)
    {
        foreach (var d in Dirs) Directory.CreateDirectory(Path.Combine(bas, d));
        return "SK_OK 0 N";
    }

    // ------------------------------------------------------------------ New Target
    // ZBrush's Stager keeps ONE world-space transform D (Home -> Target) per SubTool plus which
    // stage the SubTool is on; Switch Stage applies D or its inverse to the current points.
    // Moving the SubTool never changes D, so after turning it on Target the Home moves too, and
    // once both stages exist Home Stage / Target Stage cannot be stored again.
    // S.Copy / S.Paste copy D from another SubTool and make the pasted one "on Home".
    // So the plugin builds D on fresh helper SubTools and pastes it:
    //   helper 1: Home X0, Target D1(X0), D1 = N -> H   (paste on the SubTool at N, Switch -> H)
    //   helper 2: Home X0, Target D2(X0), D2 = H -> N   (paste on it at H, Switch -> N = Target)
    // mode=repose: H = rp/home/<name>.obj (remembered by Start), N = rp/new/<name>.obj (now).
    // Writes rp/t0|t1|t2/SK_tmp.obj = X0, D1(X0), D2(X0)  (a small box near the model).
    static string Repose(string bas, string file)
    {
        var h = ReadVerts(Path.Combine(bas, "rp/home", file), "NOREC");
        var n = ReadVerts(Path.Combine(bas, "rp/new", file), "NONEW");
        if (h.Count == 0 || h.Count != n.Count) throw new SKError("COUNT");
        double diag = Diag(n);
        if (diag <= 0) throw new SKError("EMPTY");
        if (MaxDist(h, n) <= diag * 1e-4) throw new SKError("SAMEPOSE");
        double err;
        Sim d2 = Fit(h, n, out err);
        int deformed = err > diag * 1e-3 ? 1 : 0;

        // X0: a small irregular box (not planar, no symmetry) at the model's centre
        var c = Center(n);
        double s = diag * 0.15;
        double[][] box = {
            new[] { 0.0, 0.0, 0.0 }, new[] { 1.0, 0.0, 0.0 }, new[] { 1.0, 0.7, 0.0 }, new[] { 0.0, 0.7, 0.0 },
            new[] { 0.0, 0.0, 0.45 }, new[] { 1.0, 0.0, 0.45 }, new[] { 1.2, 0.8, 0.6 }, new[] { 0.0, 0.7, 0.45 } };
        var x0 = new List<double[]>();
        foreach (var b in box) x0.Add(new[] { c[0] + s * (b[0] - 0.5), c[1] + s * (b[1] - 0.4), c[2] + s * (b[2] - 0.25) });
        int[][] faces = { new[] { 1, 4, 3, 2 }, new[] { 5, 6, 7, 8 }, new[] { 1, 2, 6, 5 },
                          new[] { 2, 3, 7, 6 }, new[] { 3, 4, 8, 7 }, new[] { 4, 1, 5, 8 } };
        var x1 = new List<double[]>(); var x2 = new List<double[]>();
        foreach (var p in x0) { x1.Add(d2.Inverse(p)); x2.Add(d2.Apply(p)); }
        WriteObj(Path.Combine(bas, "rp/t0", "SK_tmp.obj"), x0, faces);
        WriteObj(Path.Combine(bas, "rp/t1", "SK_tmp.obj"), x1, faces);
        WriteObj(Path.Combine(bas, "rp/t2", "SK_tmp.obj"), x2, faces);
        File.WriteAllText(Path.Combine(bas, "rp", "last_repose.txt"),
            string.Format(IC, "file={0}\nverts={1}\ndiag={2}\nfitErr={3}\nscale={4}\n", file, n.Count, diag, err, d2.S),
            new UTF8Encoding(false));
        return "SK_OK " + deformed + " N";
    }

    // mode=verify: rp/vn = the SubTool after New Target (must be N), rp/vh = after one Switch Stage
    // (must be D2^-1(N), i.e. the remembered Home). On success the record moves to rp/done.
    static string Verify(string bas, string file)
    {
        var h = ReadVerts(Path.Combine(bas, "rp/home", file), "NOREC");
        var n = ReadVerts(Path.Combine(bas, "rp/new", file), "NONEW");
        var vn = ReadVerts(Path.Combine(bas, "rp/vn", file), "NOVN");
        var vh = ReadVerts(Path.Combine(bas, "rp/vh", file), "NOVH");
        if (h.Count != n.Count || vn.Count != n.Count || vh.Count != n.Count) throw new SKError("COUNT");
        double err;
        Sim d2 = Fit(h, n, out err);
        var back = new List<double[]>();
        foreach (var p in n) back.Add(d2.Inverse(p));
        double tol = Diag(n) * 1e-4;
        double eN = MaxDist(vn, n), eH = MaxDist(vh, back);
        File.WriteAllText(Path.Combine(bas, "rp", "last_verify.txt"),
            string.Format(IC, "file={0}\nerrTarget={1}\nerrHome={2}\ntol={3}\n", file, eN, eH, tol), new UTF8Encoding(false));
        if (eN > tol) throw new SKError("VERIFY_T");
        if (eH > tol) throw new SKError("VERIFY_H");
        string done = Path.Combine(bas, "rp/done", file);
        if (File.Exists(done)) File.Delete(done);
        File.Move(Path.Combine(bas, "rp/home", file), done);
        return "SK_OK 0 OK";
    }

    static double[] Center(List<double[]> v)
    {
        double[] lo = { double.MaxValue, double.MaxValue, double.MaxValue };
        double[] hi = { double.MinValue, double.MinValue, double.MinValue };
        foreach (var p in v)
            for (int k = 0; k < 3; k++) { lo[k] = Math.Min(lo[k], p[k]); hi[k] = Math.Max(hi[k], p[k]); }
        return new[] { (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2 };
    }

    static void WriteObj(string path, List<double[]> v, int[][] faces)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(path));
        var sb = new StringBuilder();
        foreach (var p in v)
            sb.Append("v ").Append(p[0].ToString("R", IC)).Append(' ').Append(p[1].ToString("R", IC))
              .Append(' ').Append(p[2].ToString("R", IC)).Append('\n');
        foreach (var f in faces) sb.Append("f ").Append(string.Join(" ", f)).Append('\n');
        File.WriteAllText(path, sb.ToString(), new UTF8Encoding(false));
    }

    // mode=label. ZBrush cannot tell which stage a SubTool is on, so the plugin:
    //   exports C (cur), Switch Stage -> exports O (other), Switch Stage back,
    //   stores Target Stage at C, Switch Stage -> exports P (probe).
    //   (Home Stage is greyed out once both stages exist; Target Stage is not.)
    // If C was the Target stage, storing Target changed nothing and P = O (the Home).
    // If C was the Home stage, Home and Target are now the same and P = C.
    // Writes home/<name>.obj and target/<name>.obj, answers SK_OK 0 H|T (the stage C is on).
    static string Label(string bas, string file)
    {
        string cPath = Path.Combine(bas, "cur", file), oPath = Path.Combine(bas, "other", file);
        var c = ReadVerts(cPath, "NOCUR");
        var o = ReadVerts(oPath, "NOOTHER");
        var p = ReadVerts(Path.Combine(bas, "probe", file), "NOPROBE");
        if (c.Count == 0 || c.Count != o.Count || c.Count != p.Count) throw new SKError("COUNT");
        double diag = Diag(c);
        if (diag <= 0) throw new SKError("EMPTY");
        double tol = diag * 1e-4;
        if (MaxDist(c, o) <= tol) throw new SKError("SAMESTAGE");
        double dc = MaxDist(p, c), dO = MaxDist(p, o);
        string pose;
        if (dO <= tol) pose = "T";
        else if (dc <= tol) pose = "H";
        else throw new SKError("NOTSTAGE");
        Directory.CreateDirectory(Path.Combine(bas, "home"));
        Directory.CreateDirectory(Path.Combine(bas, "target"));
        File.Copy(pose == "H" ? cPath : oPath, Path.Combine(bas, "home", file), true);
        File.Copy(pose == "H" ? oPath : cPath, Path.Combine(bas, "target", file), true);
        return "SK_OK 0 " + pose;
    }

    // mode=mid. Mirror And Weld mirrors across the world X/Y/Z = 0 plane, so the open seam of a
    // half model must lie on that plane at the Home stage. Reads home/<name>.obj and answers
    //   SK_OK 0 C  closed mesh (no open edge: nothing to check, e.g. an ear copied across)
    //   SK_OK 0 M  some open edge loop lies entirely on the X, Y or Z = 0 plane
    //   SK_OK 0 X  there are open edges but no loop lies on a center plane (it will not weld)
    static string Mid(string path)
    {
        var v = ReadVerts(path, "NOHOME");
        if (v.Count == 0) throw new SKError("EMPTY");
        var count = new Dictionary<long, int>();
        foreach (var line in File.ReadLines(path))
        {
            if (line.Length < 2 || line[0] != 'f' || (line[1] != ' ' && line[1] != '\t')) continue;
            var p = line.Split(new[] { ' ', '\t' }, StringSplitOptions.RemoveEmptyEntries);
            var idx = new List<int>();
            for (int i = 1; i < p.Length; i++)
            {
                string s = p[i]; int k = s.IndexOf('/'); if (k >= 0) s = s.Substring(0, k);
                int n = int.Parse(s, IC);
                idx.Add(n < 0 ? v.Count + n : n - 1);
            }
            for (int i = 0; i < idx.Count; i++)
            {
                int a = idx[i], b = idx[(i + 1) % idx.Count];
                long key = a < b ? ((long)a << 32) | (uint)b : ((long)b << 32) | (uint)a;
                int c; count.TryGetValue(key, out c); count[key] = c + 1;
            }
        }
        // open edges -> loops (connected groups of open-edge vertices)
        var adj = new Dictionary<int, List<int>>();
        foreach (var kv in count)
        {
            if (kv.Value != 1) continue;
            int a = (int)(kv.Key >> 32), b = (int)(kv.Key & 0xffffffffL);
            if (!adj.ContainsKey(a)) adj[a] = new List<int>();
            if (!adj.ContainsKey(b)) adj[b] = new List<int>();
            adj[a].Add(b); adj[b].Add(a);
        }
        if (adj.Count == 0) return "SK_OK 0 C";
        double tol = Math.Max(Diag(v) * 1e-3, 1e-5);
        var seen = new HashSet<int>();
        foreach (int start in adj.Keys)
        {
            if (seen.Contains(start)) continue;
            var loop = new List<int>();
            var stack = new Stack<int>(); stack.Push(start); seen.Add(start);
            while (stack.Count > 0)
            {
                int q = stack.Pop(); loop.Add(q);
                foreach (int r in adj[q]) if (seen.Add(r)) stack.Push(r);
            }
            for (int axis = 0; axis < 3; axis++)
            {
                bool on = true;
                foreach (int q in loop) if (Math.Abs(v[q][axis]) > tol) { on = false; break; }
                if (on) return "SK_OK 0 M";
            }
        }
        return "SK_OK 0 X";
    }

    static double MaxDist(List<double[]> a, List<double[]> b)
    {
        double m = 0;
        for (int i = 0; i < a.Count; i++)
        {
            double dx = a[i][0] - b[i][0], dy = a[i][1] - b[i][1], dz = a[i][2] - b[i][2];
            m = Math.Max(m, Math.Sqrt(dx * dx + dy * dy + dz * dz));
        }
        return m;
    }

    // ------------------------------------------------------------------ OBJ
    static bool IsVertLine(string line)
    {
        return line.Length > 2 && line[0] == 'v' && (line[1] == ' ' || line[1] == '\t');
    }

    static List<double[]> ReadVerts(string path, string missing)
    {
        if (!File.Exists(path)) throw new SKError(missing);
        var list = new List<double[]>();
        foreach (var line in File.ReadLines(path))
        {
            if (!IsVertLine(line)) continue;
            var p = line.Split(new[] { ' ', '\t' }, StringSplitOptions.RemoveEmptyEntries);
            if (p.Length < 4) throw new SKError("BADOBJ");
            list.Add(new[] {
                double.Parse(p[1], IC), double.Parse(p[2], IC), double.Parse(p[3], IC) });
        }
        return list;
    }

    // Copy the OBJ line by line, replacing only the vertex positions.
    static void WriteMoved(string src, string dst, Sim sim)
    {
        var sb = new StringBuilder();
        foreach (var line in File.ReadLines(src))
        {
            if (IsVertLine(line))
            {
                var p = line.Split(new[] { ' ', '\t' }, StringSplitOptions.RemoveEmptyEntries);
                var x = new[] { double.Parse(p[1], IC), double.Parse(p[2], IC), double.Parse(p[3], IC) };
                var y = sim.Apply(x);
                sb.Append("v ").Append(y[0].ToString("R", IC)).Append(' ')
                  .Append(y[1].ToString("R", IC)).Append(' ').Append(y[2].ToString("R", IC));
                for (int i = 4; i < p.Length; i++) sb.Append(' ').Append(p[i]);
                sb.Append('\n');
            }
            else
            {
                sb.Append(line).Append('\n');
            }
        }
        string tmp = dst + ".tmp";
        File.WriteAllText(tmp, sb.ToString(), new UTF8Encoding(false));
        if (File.Exists(dst)) File.Delete(dst);
        File.Move(tmp, dst);
    }

    static double Diag(List<double[]> v)
    {
        double[] lo = { double.MaxValue, double.MaxValue, double.MaxValue };
        double[] hi = { double.MinValue, double.MinValue, double.MinValue };
        foreach (var p in v)
            for (int k = 0; k < 3; k++) { lo[k] = Math.Min(lo[k], p[k]); hi[k] = Math.Max(hi[k], p[k]); }
        double d = 0;
        for (int k = 0; k < 3; k++) d += (hi[k] - lo[k]) * (hi[k] - lo[k]);
        return Math.Sqrt(d);
    }

    // ------------------------------------------------------------------ similarity fit
    class Sim
    {
        public double S = 1;
        public double[,] R = { { 1, 0, 0 }, { 0, 1, 0 }, { 0, 0, 1 } };
        public double[] T = new double[3];
        public double[] Apply(double[] x)
        {
            var y = new double[3];
            for (int i = 0; i < 3; i++)
                y[i] = S * (R[i, 0] * x[0] + R[i, 1] * x[1] + R[i, 2] * x[2]) + T[i];
            return y;
        }
        // x = R^T (y - T) / S
        public double[] Inverse(double[] y)
        {
            var d = new[] { y[0] - T[0], y[1] - T[1], y[2] - T[2] };
            var x = new double[3];
            for (int i = 0; i < 3; i++)
                x[i] = (R[0, i] * d[0] + R[1, i] * d[1] + R[2, i] * d[2]) / S;
            return x;
        }
    }

    // Horn (1987) closed-form absolute orientation with uniform scale.
    // maxErr = largest distance between the fitted and the real point.
    static Sim Fit(List<double[]> a, List<double[]> b, out double maxErr)
    {
        int n = a.Count;
        var ca = new double[3]; var cb = new double[3];
        for (int i = 0; i < n; i++)
            for (int k = 0; k < 3; k++) { ca[k] += a[i][k]; cb[k] += b[i][k]; }
        for (int k = 0; k < 3; k++) { ca[k] /= n; cb[k] /= n; }

        var M = new double[3, 3];
        double sa = 0;
        for (int i = 0; i < n; i++)
        {
            double ax = a[i][0] - ca[0], ay = a[i][1] - ca[1], az = a[i][2] - ca[2];
            double bx = b[i][0] - cb[0], by = b[i][1] - cb[1], bz = b[i][2] - cb[2];
            double[] pa = { ax, ay, az }, pb = { bx, by, bz };
            for (int r = 0; r < 3; r++)
                for (int c = 0; c < 3; c++) M[r, c] += pa[r] * pb[c];
            sa += ax * ax + ay * ay + az * az;
        }
        double Sxx = M[0, 0], Sxy = M[0, 1], Sxz = M[0, 2];
        double Syx = M[1, 0], Syy = M[1, 1], Syz = M[1, 2];
        double Szx = M[2, 0], Szy = M[2, 1], Szz = M[2, 2];
        var N = new double[4, 4] {
            { Sxx + Syy + Szz, Syz - Szy,        Szx - Sxz,        Sxy - Syx },
            { Syz - Szy,       Sxx - Syy - Szz,  Sxy + Syx,        Szx + Sxz },
            { Szx - Sxz,       Sxy + Syx,       -Sxx + Syy - Szz,  Syz + Szy },
            { Sxy - Syx,       Szx + Sxz,        Syz + Szy,       -Sxx - Syy + Szz } };
        double[] q = MaxEigenvector(N);
        double w = q[0], x = q[1], y = q[2], z = q[3];
        var sim = new Sim();
        sim.R = new double[3, 3] {
            { w*w + x*x - y*y - z*z, 2*(x*y - w*z),         2*(x*z + w*y) },
            { 2*(y*x + w*z),         w*w - x*x + y*y - z*z, 2*(y*z - w*x) },
            { 2*(z*x - w*y),         2*(z*y + w*x),         w*w - x*x - y*y + z*z } };
        // scale: sum(b' . R a') / sum(|a'|^2)
        double num = 0;
        for (int r = 0; r < 3; r++)
            for (int c = 0; c < 3; c++) num += sim.R[r, c] * M[c, r];
        sim.S = sa > 0 ? num / sa : 1;
        if (sim.S <= 0) sim.S = 1;
        for (int r = 0; r < 3; r++)
            sim.T[r] = cb[r] - sim.S * (sim.R[r, 0] * ca[0] + sim.R[r, 1] * ca[1] + sim.R[r, 2] * ca[2]);

        maxErr = 0;
        for (int i = 0; i < n; i++)
        {
            var p = sim.Apply(a[i]);
            double dx = p[0] - b[i][0], dy = p[1] - b[i][1], dz = p[2] - b[i][2];
            maxErr = Math.Max(maxErr, Math.Sqrt(dx * dx + dy * dy + dz * dz));
        }
        return sim;
    }

    // Jacobi eigen decomposition of a symmetric 4x4 matrix; eigenvector of the largest eigenvalue.
    static double[] MaxEigenvector(double[,] A0)
    {
        int n = 4;
        var A = (double[,])A0.Clone();
        var V = new double[4, 4];
        for (int i = 0; i < n; i++) V[i, i] = 1;
        for (int sweep = 0; sweep < 100; sweep++)
        {
            double off = 0;
            for (int p = 0; p < n; p++) for (int q = p + 1; q < n; q++) off += A[p, q] * A[p, q];
            if (off < 1e-30) break;
            for (int p = 0; p < n; p++)
                for (int q = p + 1; q < n; q++)
                {
                    if (Math.Abs(A[p, q]) < 1e-300) continue;
                    double theta = (A[q, q] - A[p, p]) / (2 * A[p, q]);
                    double t = Math.Sign(theta) / (Math.Abs(theta) + Math.Sqrt(theta * theta + 1));
                    if (theta == 0) t = 1;
                    double c = 1 / Math.Sqrt(t * t + 1), s = t * c;
                    for (int k = 0; k < n; k++)
                    {
                        double akp = A[k, p], akq = A[k, q];
                        A[k, p] = c * akp - s * akq;
                        A[k, q] = s * akp + c * akq;
                    }
                    for (int k = 0; k < n; k++)
                    {
                        double apk = A[p, k], aqk = A[q, k];
                        A[p, k] = c * apk - s * aqk;
                        A[q, k] = s * apk + c * aqk;
                    }
                    for (int k = 0; k < n; k++)
                    {
                        double vkp = V[k, p], vkq = V[k, q];
                        V[k, p] = c * vkp - s * vkq;
                        V[k, q] = s * vkp + c * vkq;
                    }
                }
        }
        int best = 0;
        for (int i = 1; i < n; i++) if (A[i, i] > A[best, best]) best = i;
        var v = new double[4];
        double len = 0;
        for (int i = 0; i < n; i++) { v[i] = V[i, best]; len += v[i] * v[i]; }
        len = Math.Sqrt(len);
        for (int i = 0; i < n; i++) v[i] /= len;
        return v;
    }
}
