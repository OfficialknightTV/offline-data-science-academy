using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Net;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;
using System.Windows.Forms;

internal static class AcademyDesktop {
    internal static string Root = AppDomain.CurrentDomain.BaseDirectory.TrimEnd(Path.DirectorySeparatorChar);
    internal static string Data;
    internal static string Session;
    internal static string Url;
    internal static Process Server;
    internal static bool OpenOnStart = true;
    internal static StreamWriter Log;
    internal static readonly JavaScriptSerializer Json = new JavaScriptSerializer();

    // Windows command-line quoting, including trailing backslashes.
    internal static string Quote(string value) {
        StringBuilder result = new StringBuilder("\""); int slashes = 0;
        foreach (char c in value) {
            if (c == '\\') { slashes++; continue; }
            if (c == '"') result.Append('\\', slashes * 2 + 1);
            else result.Append('\\', slashes);
            result.Append(c); slashes = 0;
        }
        result.Append('\\', slashes * 2); return result.Append('"').ToString();
    }

    internal static void WriteLog(string message) {
        lock (Json) { if (Log != null) { Log.WriteLine(DateTime.UtcNow.ToString("o") + " " + message); Log.Flush(); } }
    }

    internal static ProcessStartInfo Python(string extra) {
        ProcessStartInfo info = new ProcessStartInfo(Path.Combine(Root, "runtime", "python.exe"));
        info.Arguments = Quote(Path.Combine(Root, "app", "desktop", "bootstrap.py")) +
            " --data-dir " + Quote(Data) + " " + extra;
        info.WorkingDirectory = Path.Combine(Root, "app");
        info.UseShellExecute = false; info.CreateNoWindow = true;
        info.RedirectStandardInput = true; info.RedirectStandardOutput = true; info.RedirectStandardError = true;
        info.EnvironmentVariables.Remove("ACADEMY_PROJECT_ROOT");
        info.EnvironmentVariables.Remove("ACADEMY_APP_ROOT");
        info.EnvironmentVariables.Remove("ACADEMY_DATA_ROOT");
        info.EnvironmentVariables["PYTHONIOENCODING"] = "utf-8";
        info.EnvironmentVariables.Remove("ACADEMY_LAB_PYTHON");
        info.EnvironmentVariables["ACADEMY_LAB_PYTHON"]=Path.Combine(Root,@"Tools\science\Scripts\python.exe");
        info.EnvironmentVariables.Remove("ACADEMY_TOOLS_ROOT");
        info.EnvironmentVariables["ACADEMY_REUSE_USER_SITE"]="0";
        string tools = Path.Combine(Data, "dependencies.json");
        if (File.Exists(tools)) {
            try {
                Dictionary<string, object> report = Json.Deserialize<Dictionary<string, object>>(File.ReadAllText(tools));
                string selected = report.ContainsKey("selected_python") ? Convert.ToString(report["selected_python"]) : null;
                string selection=report.ContainsKey("python_selection")?Convert.ToString(report["python_selection"]):"";
                bool inPrivate=!String.IsNullOrEmpty(selected)&&Path.GetFullPath(selected).StartsWith(Path.Combine(Root,"Tools")+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase);
                if(!inPrivate && selection!="external-explicit" && selection!="detected")selected=null;
                if (!String.IsNullOrEmpty(selected) && Path.IsPathRooted(selected) && File.Exists(selected)) {
                    info.EnvironmentVariables["ACADEMY_LAB_PYTHON"] = selected;
                    string toolsRoot=Path.Combine(Root,"Tools");
                    string git=null;
                    if(report.ContainsKey("selected_tools")){Dictionary<string,object> chosen=Json.Deserialize<Dictionary<string,object>>(Json.Serialize(report["selected_tools"]));if(chosen.ContainsKey("git"))git=Convert.ToString(chosen["git"]);}
                    AcademyToolEnvironment.Apply(info,toolsRoot,selected,git);
                    info.EnvironmentVariables["ACADEMY_TOOLS_ROOT"]=toolsRoot;
                    bool userSite=report.ContainsKey("python_user_site")&&Convert.ToBoolean(report["python_user_site"]);
                    info.EnvironmentVariables["ACADEMY_REUSE_USER_SITE"]=userSite?"1":"0";
                    info.EnvironmentVariables["PYTHONNOUSERSITE"]=userSite?"0":"1";
                    info.EnvironmentVariables["PYTHONIOENCODING"]="utf-8";
                }
            } catch (Exception error) { WriteLog("Learning tools report could not be read: " + error.Message); }
        }
        return info;
    }

    internal static string StartServer() {
        if (File.Exists(Session)) File.Delete(Session);
        Server = new Process(); Server.StartInfo = Python("--ready-file " + Quote(Session));
        Server.OutputDataReceived += delegate(object s, DataReceivedEventArgs e) { if (e.Data != null) WriteLog(e.Data); };
        Server.ErrorDataReceived += delegate(object s, DataReceivedEventArgs e) { if (e.Data != null) WriteLog(e.Data); };
        Server.Start(); Server.BeginOutputReadLine(); Server.BeginErrorReadLine();
        Stopwatch elapsed = Stopwatch.StartNew();
        while (elapsed.Elapsed.TotalSeconds < 45) {
            if (Server.HasExited) throw new Exception("The Academy could not start. See desktop.log in your saved-files folder.");
            if (File.Exists(Session)) {
                try {
                    Dictionary<string, object> state = Json.Deserialize<Dictionary<string, object>>(File.ReadAllText(Session));
                    string url = (string)state["url"];
                    Uri parsed = new Uri(url);
                    if (parsed.Scheme != "http" || parsed.Host != "127.0.0.1") throw new Exception("Invalid local session address.");
                    HttpWebRequest request = (HttpWebRequest)WebRequest.Create(url + "/api/runtime");
                    request.Timeout = 1500; request.Proxy = null;
                    using (HttpWebResponse response = (HttpWebResponse)request.GetResponse()) {
                        if (response.StatusCode == HttpStatusCode.OK) { Url = url; return url; }
                    }
                } catch (IOException) { } catch (WebException) { } catch (ArgumentException) { }
            }
            Thread.Sleep(100);
        }
        throw new Exception("Startup took too long. Close the Academy and open it again; your saved progress is retained.");
    }

    internal static void StopServer() {
        Process child = Server; Server = null;
        if (child == null) return;
        try {
            if (!child.HasExited) {
                child.StandardInput.WriteLine("quit"); child.StandardInput.Flush();
                if (!child.WaitForExit(7000)) child.Kill();
            }
            child.WaitForExit();
        } catch (InvalidOperationException) { } catch (IOException) { }
        child.Dispose();
    }

    internal static void OpenAcademy() {
        string[] candidates = {
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86), "Microsoft", "Edge", "Application", "msedge.exe"),
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), "Microsoft", "Edge", "Application", "msedge.exe")
        };
        foreach (string edge in candidates) if (File.Exists(edge)) {
            Process.Start(new ProcessStartInfo(edge, "--app=" + Quote(Url + "/#dashboard") +
                " --user-data-dir=" + Quote(Path.Combine(Data, "browser")) + " --no-first-run") { UseShellExecute = false });
            return;
        }
        Process.Start(new ProcessStartInfo(Url + "/#dashboard") { UseShellExecute = true });
    }

    [STAThread]
    private static int Main(string[] args) {
        try { return Run(args); }
        catch (Exception error) {
            if (Array.IndexOf(args, "--smoke-test") < 0)
                MessageBox.Show("The Academy could not open its saved-files folder. " + error.Message,
                    "MBANI Academy", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }

    private static int Run(string[] args) {
        Application.EnableVisualStyles(); Application.SetCompatibleTextRenderingDefault(false);
        string data = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "MBANI Academy", "Learner");
        bool smoke = false;
        for (int i = 0; i < args.Length; i++) {
            if (args[i] == "--data-dir" && i + 1 < args.Length) data = args[++i];
            else if (args[i] == "--smoke-test") smoke = true;
            else if (args[i] == "--no-open") OpenOnStart = false;
            else { MessageBox.Show("Unknown launch option.", "MBANI Academy"); return 2; }
        }
        Data = Path.GetFullPath(data); Directory.CreateDirectory(Data);
        Session = Path.Combine(Data, "desktop-session.json");
        string key;
        using (SHA256 sha = SHA256.Create()) key = BitConverter.ToString(sha.ComputeHash(Encoding.UTF8.GetBytes(Data.ToUpperInvariant()))).Replace("-", "").Substring(0, 20);
        bool created;
        using (Mutex mutex = new Mutex(true, "Local\\MBANI.Academy." + key, out created)) {
            if (!created) {
                if (File.Exists(Session)) {
                    try {
                        Url = (string)Json.Deserialize<Dictionary<string, object>>(File.ReadAllText(Session))["url"];
                        Uri existing = new Uri(Url);
                        if (OpenOnStart && existing.Host == "127.0.0.1" && existing.Scheme == "http") OpenAcademy();
                    } catch (Exception) { MessageBox.Show("The Academy is starting. Please try again shortly.", "MBANI Academy"); }
                }
                return 0;
            }
            using (Mutex setupGuard = new Mutex(false, "Local\\MBANI.Academy.SetupGuard")) try {
                Log = new StreamWriter(Path.Combine(Data, "desktop.log"), true, Encoding.UTF8);
                string toolsReport = Path.Combine(Data, "dependencies.json");
                string checker = Path.Combine(Root, "MBANI Setup Check.exe");
                if (!smoke && OpenOnStart && !File.Exists(toolsReport) && File.Exists(checker)) {
                    using (Process tools = Process.Start(new ProcessStartInfo(checker, "--setup --tools-root " + Quote(Path.Combine(Root,"Tools")) + " --report " + Quote(toolsReport)) {UseShellExecute=false})) {
                        tools.WaitForExit(); if (tools.ExitCode != 0) return tools.ExitCode;
                    }
                }
                StartServer();
                if (smoke) {
                    File.WriteAllText(Path.Combine(Data, "desktop-smoke.json"), Json.Serialize(new { passed = true, url = Url, bundledRuntime = true }));
                } else Application.Run(new AcademyWindow());
                return 0;
            } catch (Exception error) {
                WriteLog(error.ToString());
                if (!smoke) MessageBox.Show(error.Message, "MBANI Academy", MessageBoxButtons.OK, MessageBoxIcon.Error);
                return 1;
            } finally { StopServer(); if (Log != null) { Log.Dispose(); Log = null; } mutex.ReleaseMutex(); }
        }
    }
}

internal sealed class AcademyWindow : Form {
    internal AcademyWindow() {
        Text = "MBANI Academy"; ClientSize = new Size(520, 270); StartPosition = FormStartPosition.CenterScreen;
        Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        FormBorderStyle = FormBorderStyle.FixedDialog; MaximizeBox = false;
        BackColor = Color.FromArgb(247, 247, 245); Font = new Font("Segoe UI", 10);
        Label heading = new Label { Text = "MBANI Academy", Font = new Font("Segoe UI", 22, FontStyle.Bold), AutoSize = true, Location = new Point(24, 20) };
        Label description = new Label { Text = "Your Academy is running on this PC.\nKeep this window open while learning.\nClosing it stops the local app; your progress stays saved.", AutoSize = true, Location = new Point(26, 78) };
        Controls.Add(heading); Controls.Add(description);
        Button open = ButtonAt("Open Academy", 26, 152, 205); open.BackColor = Color.FromArgb(154, 91, 0); open.ForeColor = Color.White;
        open.Click += delegate { AcademyDesktop.OpenAcademy(); };
        Button files = ButtonAt("Open saved files", 249, 152, 235);
        files.Click += delegate { Process.Start(new ProcessStartInfo("explorer.exe", AcademyDesktop.Quote(AcademyDesktop.Data)) { UseShellExecute = false }); };
        Button restore = ButtonAt("Restore a progress backup…", 26, 208, 280);
        restore.Click += delegate { RestoreProgress(); };
        Button tools = ButtonAt("Learning tools…", 322, 208, 162);
        tools.Click += delegate { Process.Start(new ProcessStartInfo(Path.Combine(AcademyDesktop.Root, "MBANI Setup Check.exe"), "--setup --tools-root " + AcademyDesktop.Quote(Path.Combine(AcademyDesktop.Root,"Tools")) + " --report " + AcademyDesktop.Quote(Path.Combine(AcademyDesktop.Data, "dependencies.json"))) {UseShellExecute=false}); };
        Shown += delegate { if (AcademyDesktop.OpenOnStart) AcademyDesktop.OpenAcademy(); };
    }
    private Button ButtonAt(string text, int x, int y, int width) {
        Button button = new Button { Text = text, Location = new Point(x,y), Size = new Size(width,42), FlatStyle = FlatStyle.Flat };
        Controls.Add(button); return button;
    }
    private void RestoreProgress() {
        using (OpenFileDialog picker = new OpenFileDialog { Title = "Choose an Academy progress backup", Filter = "Academy backup (*.zip)|*.zip", CheckFileExists = true }) {
            if (picker.ShowDialog(this) != DialogResult.OK) return;
            if (MessageBox.Show(this, "Replace this installed app's progress with the selected backup? A safety copy of existing progress will be retained. Your original source installation is unchanged.", "Restore progress", MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes) return;
            Enabled = false;
            try {
                AcademyDesktop.StopServer();
                using (Process restore = new Process { StartInfo = AcademyDesktop.Python("--restore " + AcademyDesktop.Quote(picker.FileName)) }) {
                    restore.OutputDataReceived += delegate(object s, DataReceivedEventArgs e) { if (e.Data != null) AcademyDesktop.WriteLog(e.Data); };
                    restore.ErrorDataReceived += delegate(object s, DataReceivedEventArgs e) { if (e.Data != null) AcademyDesktop.WriteLog(e.Data); };
                    restore.Start(); restore.BeginOutputReadLine(); restore.BeginErrorReadLine();
                    if (!restore.WaitForExit(30000)) { restore.Kill(); throw new Exception("Restore did not finish. Read desktop.log before retrying."); }
                    if (restore.ExitCode != 0) throw new Exception("The backup could not be restored. Read desktop.log for the reason.");
                }
                MessageBox.Show(this, "Progress restored. Reopen the Academy view to continue.", "MBANI Academy");
            } catch (Exception error) { MessageBox.Show(this, error.Message, "MBANI Academy"); }
            finally { try { AcademyDesktop.StartServer(); } catch (Exception error) { MessageBox.Show(this, error.Message, "MBANI Academy"); Close(); } Enabled = true; }
        }
    }
}
