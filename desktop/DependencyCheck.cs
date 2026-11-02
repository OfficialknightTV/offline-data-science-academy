using System;
using System.Collections;
using System.Collections.Generic;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using Microsoft.Win32;

internal sealed class ToolDefinition {
    public string id {get;set;} public string title {get;set;} public string purpose {get;set;}
    public string url {get;set;} public string kind {get;set;} public string module {get;set;}
    public bool advanced {get;set;}
}
internal sealed class ToolResult {
    public string id, title, purpose, url, state, detail;
    public bool advanced;
}
internal sealed class SetupReport {
    public int format = 1;
    public string checked_at_utc, selected_python, tools_root, python_selection;
    public bool core_ready, advanced_ready, can_create_venv;
    public List<ToolResult> tools = new List<ToolResult>();
    public string user_choice = "not completed";
}
internal sealed class CommandResult { public int code; public string output, error; public bool timed_out; }

internal static class LearningTools {
    internal static readonly string Root = AppDomain.CurrentDomain.BaseDirectory;
    internal static readonly JavaScriptSerializer Json = new JavaScriptSerializer();
    internal static List<string> LastCandidates = new List<string>();
    internal static string ManagedRoot = Path.Combine(Root,"Tools");
    private static readonly List<Process> OwnedProcesses=new List<Process>();private static bool stopping;
    internal static void StopProbes(){lock(OwnedProcesses){stopping=true;foreach(Process process in OwnedProcesses)try{if(!process.HasExited)process.Kill();}catch{}OwnedProcesses.Clear();}}

    internal static string Quote(string value) {
        StringBuilder b = new StringBuilder("\""); int n = 0;
        foreach (char c in value) {
            if (c == '\\') { n++; continue; }
            b.Append('\\', c == '"' ? n * 2 + 1 : n); b.Append(c); n = 0;
        }
        b.Append('\\', n * 2); return b.Append('"').ToString();
    }
    internal static CommandResult Run(string executable, string arguments, int seconds) {
        CommandResult r = new CommandResult(); StringBuilder output = new StringBuilder(), error = new StringBuilder();
        try {
            using (Process p = new Process()) {
                lock(OwnedProcesses){if(stopping){r.timed_out=true;r.code=-1;return r;}OwnedProcesses.Add(p);}
                p.StartInfo = new ProcessStartInfo(executable, arguments) {
                    UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true,
                    RedirectStandardError = true, WorkingDirectory = Root };
                if (Directory.Exists(ManagedRoot)) AcademyToolEnvironment.Apply(p.StartInfo,ManagedRoot,executable,null);
                p.OutputDataReceived += delegate(object s, DataReceivedEventArgs e) { if (e.Data != null) lock(output) output.AppendLine(e.Data); };
                p.ErrorDataReceived += delegate(object s, DataReceivedEventArgs e) { if (e.Data != null) lock(error) error.AppendLine(e.Data); };
                lock(OwnedProcesses){if(stopping){r.timed_out=true;r.code=-1;return r;}p.Start();}p.BeginOutputReadLine();p.BeginErrorReadLine();
                if (!p.WaitForExit(seconds * 1000)) { r.timed_out = true; p.Kill(); p.WaitForExit(); }
                else p.WaitForExit();
                r.code = p.ExitCode;
            }
        } catch (Exception e) { r.code = -1; error.Append(e.Message); }
        r.output = output.ToString(); r.error = error.ToString(); return r;
    }
    internal static Dictionary<string, object> Object(object value) { return value as Dictionary<string, object> ?? new Dictionary<string, object>(); }
    internal static Dictionary<string, object> Child(Dictionary<string, object> value, string key) { return value.ContainsKey(key) ? Object(value[key]) : new Dictionary<string, object>(); }
    internal static string Text(Dictionary<string, object> value, string key) { return value.ContainsKey(key) ? Convert.ToString(value[key]) : ""; }
    internal static string ModuleState(Dictionary<string, object> probe, string name) { return Text(Child(Child(probe, "modules"), name), "state"); }
    internal static bool FullPython(Dictionary<string, object> probe) {
        try {
            IList version = (IList)probe["version"];
            return Convert.ToInt32(version[0]) == 3 && Convert.ToInt32(version[1]) >= 11 && Convert.ToInt32(probe["bits"]) == 64 &&
                new string[] {"pip", "venv"}.All(n => new string[] {"ready", "present"}.Contains(ModuleState(probe,n)));
        } catch { return false; }
    }
    internal static bool ExcludedPython(string path) {
        if (String.IsNullOrEmpty(path) || !Path.IsPathRooted(path) || !File.Exists(path)) return true;
        if (path.IndexOf("\\Microsoft\\WindowsApps\\", StringComparison.OrdinalIgnoreCase) >= 0) return true;
        string directory = Path.GetDirectoryName(Path.GetFullPath(path));
        if (String.Equals(directory, Path.Combine(Root, "runtime").TrimEnd('\\'), StringComparison.OrdinalIgnoreCase)) return true;
        try { return new FileInfo(path).Length == 0 || Directory.GetFiles(directory, "python*._pth").Length > 0; }
        catch { return true; }
    }
    internal static string FromPath(string name) {
        foreach (string folder in (Environment.GetEnvironmentVariable("PATH") ?? "").Split(';')) {
            try { string candidate = Path.Combine(folder.Trim('"'), name); if (candidate.IndexOf("\\Microsoft\\WindowsApps\\",StringComparison.OrdinalIgnoreCase)>=0)continue;if (File.Exists(candidate)) return Path.GetFullPath(candidate); } catch { }
        }
        return null;
    }
    internal static string AppPath(string name) {
        foreach (RegistryHive hive in new RegistryHive[] {RegistryHive.CurrentUser,RegistryHive.LocalMachine})
            foreach (RegistryView view in new RegistryView[] {RegistryView.Registry64,RegistryView.Registry32})
                try { using (RegistryKey root = RegistryKey.OpenBaseKey(hive,view)) using (RegistryKey key = root.OpenSubKey(@"Software\Microsoft\Windows\CurrentVersion\App Paths\" + name)) {
                    string value = key == null ? null : Convert.ToString(key.GetValue(null));
                    if (!String.IsNullOrEmpty(value) && File.Exists(value.Trim('"'))) return value.Trim('"');
                } } catch { }
        return null;
    }
    internal static string FirstFile(params string[] files) { return files.FirstOrDefault(p => !String.IsNullOrEmpty(p) && File.Exists(p)); }
    internal static List<string> Candidates(string preferred) {
        List<string> paths = new List<string>(); Action<string> add = delegate(string p) {
            if (!String.IsNullOrEmpty(p) && !ExcludedPython(p) && !paths.Any(x => String.Equals(x,p,StringComparison.OrdinalIgnoreCase))) paths.Add(Path.GetFullPath(p)); };
        add(preferred);
        add(Path.Combine(ManagedRoot,@"science\Scripts\python.exe"));
        return paths;
    }
    internal static Dictionary<string, object> Probe(string python, bool light) {
        if (ExcludedPython(python)) return new Dictionary<string,object> {{"error","Choose a full external Python; Store aliases and the bundled runtime are excluded."}};
        CommandResult r = Run(python, "-I -B " + Quote(Path.Combine(Root,"probe_environment.py")) + (light ? " --light" : ""), light ? 5 : 50);
        if (r.timed_out) return new Dictionary<string,object> {{"error","Check timed out; this environment remains unverified."}};
        string marker = "MBANI_DEPENDENCIES:";
        string line = r.output.Split(new char[]{'\r','\n'},StringSplitOptions.RemoveEmptyEntries).LastOrDefault(x=>x.StartsWith(marker));
        try { if (r.code == 0 && line != null) return Json.Deserialize<Dictionary<string,object>>(line.Substring(marker.Length)); } catch { }
        return new Dictionary<string,object> {{"error","Python check failed: " + (r.error.Length > 200 ? r.error.Substring(0,200) : r.error)}};
    }
    internal static int FrameworkRelease() {
        foreach(RegistryView view in new RegistryView[] {RegistryView.Registry64,RegistryView.Registry32}) try {
            using(RegistryKey root=RegistryKey.OpenBaseKey(RegistryHive.LocalMachine,view)) using(RegistryKey key=root.OpenSubKey(@"SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full"))
                if(key!=null && key.GetValue("Release")!=null) return Convert.ToInt32(key.GetValue("Release"));
        } catch { }
        return 0;
    }
    [DllImport("Shlwapi.dll", CharSet=CharSet.Unicode)] private static extern uint AssocQueryString(uint flags,uint str,string assoc,string extra,StringBuilder output,ref uint count);
    [StructLayout(LayoutKind.Sequential,CharSet=CharSet.Unicode)] private struct WindowsVersion {public uint size,major,minor,build,platform;[MarshalAs(UnmanagedType.ByValTStr,SizeConst=128)]public string servicePack;}
    [DllImport("ntdll.dll",CharSet=CharSet.Unicode)] private static extern int RtlGetVersion(ref WindowsVersion version);
    internal static bool SupportedWindows(){WindowsVersion version=new WindowsVersion();version.size=(uint)Marshal.SizeOf(typeof(WindowsVersion));return Environment.Is64BitOperatingSystem && RtlGetVersion(ref version)==0 && version.major>=10;}
    internal static string Browser() {
        string edge=FirstFile(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),@"Microsoft\Edge\Application\msedge.exe"),Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),@"Microsoft\Edge\Application\msedge.exe"));
        if(edge!=null)return edge;
        try { uint count=1024;StringBuilder result=new StringBuilder((int)count); if(AssocQueryString(0,2,"http",null,result,ref count)==0 && File.Exists(result.ToString())) return result.ToString(); } catch { }
        return null;
    }
    internal static SetupReport CheckDefinitions(List<ToolDefinition> definitions,string preferred) {
        SetupReport report=new SetupReport {checked_at_utc=DateTime.UtcNow.ToString("o"),tools_root=ManagedRoot};
        Dictionary<string,string> privatePaths=ManagedTools.Paths(ManagedRoot);
        bool invalidPreferred=!String.IsNullOrEmpty(preferred) && ExcludedPython(preferred);
        LastCandidates=Candidates(preferred); string selected=null;int best=-1;
        foreach(string path in invalidPreferred ? new List<string>() : LastCandidates) {
            Dictionary<string,object> light=Probe(path,true); int score=FullPython(light) ? Child(light,"modules").Values.Count(v=>Text(Object(v),"state")=="present") : -1;
            if(!String.IsNullOrEmpty(preferred) && String.Equals(path,preferred,StringComparison.OrdinalIgnoreCase)) {selected=path;break;}
            if(score>best){best=score;selected=path;}
        }
        report.selected_python=selected;
        report.python_selection=selected==null?"private-pending":Path.GetFullPath(selected).StartsWith(ManagedRoot.TrimEnd('\\')+"\\",StringComparison.OrdinalIgnoreCase)?"private":"external-explicit";
        Dictionary<string,object> probe=invalidPreferred ? new Dictionary<string,object>{{"error","The selected Python is missing, an alias, or an embedded runtime. Choose a full learning interpreter."}} : selected==null ? new Dictionary<string,object>() : Probe(selected,false);
        report.can_create_venv=ModuleState(probe,"ensurepip")=="ready";
        string local=Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),pf=Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),pf86=Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86);
        foreach(ToolDefinition d in definitions) {
            ToolResult r=new ToolResult {id=d.id,title=d.title,purpose=d.purpose,url=d.url,advanced=d.advanced,state="missing",detail="Use Download private tools to prepare this in the Academy folder."};
            string path=null;
            if(d.kind=="windows"){if(SupportedWindows()){r.state="ready";r.detail="Supported 64-bit Windows detected.";}}
            else if(d.kind=="bundled"){r.state="bundled";r.detail="Included in the Academy package; separate from the external learning environment.";}
            else if(d.kind=="framework"){if(FrameworkRelease()>=528040){r.state="ready";r.detail=".NET Framework 4.8 or newer detected.";}}
            else if(d.kind=="browser")path=Browser();
            else if(d.kind=="python") {
                if(FullPython(probe)){r.state="ready";r.detail=selected;}
                else if(probe.ContainsKey("error")){r.state="unverified";r.detail=Text(probe,"error");}
                else r.detail="Download private tools to prepare the separate scientific Python environment.";
            } else if(d.kind=="module") {
                if(FullPython(probe)) {
                    Dictionary<string,object> module=Child(Child(probe,"modules"),d.module);r.state=Text(module,"state");
                    if(String.IsNullOrEmpty(r.state))r.state="unverified";
                    r.detail=Text(module,"version");if(r.detail=="")r.detail=Text(module,"detail");
                    if(d.id=="notebook" && r.state=="ready" && (ModuleState(probe,"ipykernel")!="ready" || ModuleState(probe,"ipykernel_launcher")!="ready")){r.state="missing";r.detail="Notebook found; its Python kernel/launcher is missing or broken in this environment.";}
                } else {r.state="unverified";r.detail="Download private tools to prepare Python and these packages together.";}
            } else if(d.kind=="spreadsheet")path=FirstFile(privatePaths["spreadsheet"]);
            else if(d.kind=="vscode")path=FirstFile(privatePaths["vscode"]);
            else if(d.kind=="git") {
                path=FirstFile(privatePaths["git"]);
                if(path!=null && Run(path,"--version",5).code!=0){r.state="broken";r.detail="Git executable was found but --version failed.";path=null;}
            } else if(d.kind=="powerbi")path=FirstFile(AppPath("PBIDesktop.exe"),Path.Combine(pf,@"Microsoft Power BI Desktop\bin\PBIDesktop.exe"));
            if(path!=null){r.state="ready";r.detail=path;}
            if(d.id=="powerbi" && r.state=="missing"){r.state="optional";r.detail="Not detected. The supplied spreadsheet/specification route remains available.";}
            report.tools.Add(r);
        }
        report.core_ready=report.tools.Where(x=>new string[]{"windows","framework","browser"}.Contains(x.id)).All(x=>x.state=="ready");
        report.advanced_ready=report.tools.Where(x=>x.advanced).All(x=>x.state=="ready");
        return report;
    }
    internal static List<ToolDefinition> Definitions() {
        Dictionary<string,object> document=Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(Path.Combine(Root,"dependencies.json")));
        List<ToolDefinition> definitions=Json.Deserialize<List<ToolDefinition>>(Json.Serialize(document["tools"]));
        if(Convert.ToInt32(document["version"])!=1 || !new string[]{"windows","framework","browser","python","notebook"}.All(id=>definitions.Any(x=>x.id==id)))throw new Exception("The dependency catalogue is incomplete.");
        return definitions;
    }
    internal static void Save(SetupReport report,string path) {
        path=Path.GetFullPath(path);Directory.CreateDirectory(Path.GetDirectoryName(path));
        string temp=path+".new";File.WriteAllText(temp,Json.Serialize(report),new UTF8Encoding(false));
        if(File.Exists(path))File.Replace(temp,path,null);else File.Move(temp,path);
        string pending=String.Join(", ",report.tools.Where(x=>x.advanced && x.state!="ready").Select(x=>x.title));
        File.WriteAllText(path+".ini","[Readiness]\r\ncore_ready="+(report.core_ready?"1":"0")+"\r\nadvanced_ready="+(report.advanced_ready?"1":"0")+"\r\npending="+pending+"\r\n",new UTF8Encoding(false));
    }
    internal static string Commands(string python) {
        if(String.IsNullOrEmpty(python))return "First install a full 64-bit Python from https://www.python.org/downloads/windows/ .\r\nThen return to this checker and select that interpreter.";
        string executable="'"+python.Replace("'","''")+"'";
        return "# Run in PowerShell. Downloads need internet; this creates a separate learning environment.\r\n"+
            "$lab = Join-Path $env:LOCALAPPDATA 'MBANI Academy\\Tools\\science'\r\n"+
            "$python = Join-Path $lab 'Scripts\\python.exe'\r\n"+
            "if (-not (Test-Path -LiteralPath $python)) {\r\n"+
            "    & "+executable+" -m venv $lab\r\n"+
            "    if ($LASTEXITCODE -ne 0) { throw 'The learning environment could not be created.' }\r\n"+
            "}\r\n"+
            "& $python -m pip install --upgrade pip\r\n"+
            "& $python -m pip install notebook ipykernel pandas numpy matplotlib scikit-learn\r\n"+
            "# For the neural-network example, use the official Windows/Pip/Python/CPU PyTorch selector:\r\n"+
            "# https://pytorch.org/get-started/locally/\r\n"+
            "# Return to setup and Check again. Browse to the new environment's Scripts\\python.exe if needed.\r\n";
    }
    internal static void Official(string url) {
        Uri uri=new Uri(url);if(uri.Scheme!="https")throw new ArgumentException("Only official HTTPS links are supported.");
        Process.Start(new ProcessStartInfo(uri.AbsoluteUri){UseShellExecute=true});
    }
    internal static void OpenPrivateTool(string id) {
        Dictionary<string,string> paths=ManagedTools.Paths(ManagedRoot);
        if(!new string[]{"vscode","spreadsheet","git"}.Contains(id) || !paths.ContainsKey(id) || !File.Exists(paths[id]))
            throw new Exception("Download private tools first. Python packages are used from the Academy's Jupyter practicals.");
        ProcessStartInfo info;
        if(id=="git") {
            info=new ProcessStartInfo(Path.Combine(Environment.GetEnvironmentVariable("WINDIR"),@"System32\cmd.exe"),"/D /K");
            info.WorkingDirectory=ManagedRoot;
        } else info=new ProcessStartInfo(paths[id]);
        info.UseShellExecute=false;
        AcademyToolEnvironment.Apply(info,ManagedRoot,paths["python"],paths["git"]);
        Process.Start(info);
    }
    internal static int SelfTest(string report) {
        List<string> checks=new List<string>();
        Action<bool,string> require=delegate(bool ok,string label){if(!ok)throw new Exception(label);checks.Add(label);};
        Dictionary<string,object> p=Json.Deserialize<Dictionary<string,object>>(@"{""version"":[3,11,0],""bits"":64,""modules"":{""pip"":{""state"":""ready""},""venv"":{""state"":""ready""},""ensurepip"":{""state"":""ready""}}}");
        require(FullPython(p),"Full supported environment accepted");p["bits"]=32;require(!FullPython(p),"32-bit external environment rejected");p["bits"]=64;
        Child(Child(p,"modules"),"pip")["state"]="missing";require(!FullPython(p),"Missing pip is not full environment");
        Child(Child(p,"modules"),"pip")["state"]="ready";p["version"]=new int[]{3,10,0};require(!FullPython(p),"Older external Python is not marked ready");
        require(!FullPython(new Dictionary<string,object>()),"Malformed probe remains unverified");
        require(ExcludedPython(Path.Combine(Root,"runtime","python.exe")),"Private embedded runtime excluded from learning environment");
        require(ExcludedPython(@"C:\Users\test\AppData\Local\Microsoft\WindowsApps\python.exe"),"Store alias excluded");
        require(Commands(@"C:\a'b\python.exe").Contains("a''b"),"PowerShell literal quoting preserves apostrophes");
        require(Commands(@"C:\existing\science\Scripts\python.exe").Contains("if (-not (Test-Path -LiteralPath $python))"),"Repair commands reuse an existing learning environment");
        require(Commands(null).Contains("python.org"),"Missing Python has official guidance");
        List<ToolDefinition> definitions=Definitions();require(definitions.Select(x=>x.id).Distinct().Count()==definitions.Count,"Unique dependency IDs");
        require(definitions.All(x=>new Uri(x.url).Scheme=="https"),"Official download actions use HTTPS");
        require(definitions.Any(x=>x.id=="torch" && x.purpose.Contains("external")) || definitions.Any(x=>x.id=="torch" && x.purpose.Contains("External")),"PyTorch tied to actual external example");
        require(!definitions.Any(x=>new string[]{"docker","ollama","tensorflow","node"}.Contains(x.id)),"Unneeded services not forced into setup");
        File.WriteAllText(report,Json.Serialize(new {passed=true,checks=checks}),new UTF8Encoding(false));return 0;
    }
    [STAThread] private static int Main(string[] args) {
        string report=null,python=null,toolsRoot=null;bool check=false,self=false,managedSelf=false,installPrivate=false;long owner=0;
        try {
            for(int i=0;i<args.Length;i++) {
                if(args[i]=="--report")report=args[++i];else if(args[i]=="--python")python=args[++i];
                else if(args[i]=="--check")check=true;else if(args[i]=="--self-test")self=true;
                else if(args[i]=="--managed-self-test"){managedSelf=true;check=true;}
                else if(args[i]=="--tools-root")toolsRoot=args[++i];else if(args[i]=="--install-private"){installPrivate=true;check=true;}
                else if(args[i]=="--owner")owner=Int64.Parse(args[++i]);else if(args[i]!="--setup")throw new ArgumentException("Unknown checker option.");
            }
            if(report==null)throw new ArgumentException("Choose a dependency report path.");
            if(self)return SelfTest(report);
            if(managedSelf)return ManagedTools.SelfTest(report);
            if(toolsRoot==null && File.Exists(report))try{Dictionary<string,object> old=Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(report));toolsRoot=Text(old,"tools_root");}catch{}
            if(!String.IsNullOrEmpty(toolsRoot))ManagedRoot=ManagedTools.NormalizeRoot(toolsRoot);
            if(python==null && File.Exists(report))try{Dictionary<string,object> prior=Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(report));string saved=Text(prior,"selected_python");string savedRoot=Text(prior,"tools_root");bool sameRoot=!String.IsNullOrEmpty(savedRoot)&&String.Equals(Path.GetFullPath(savedRoot).TrimEnd('\\'),ManagedRoot.TrimEnd('\\'),StringComparison.OrdinalIgnoreCase);if(sameRoot&&!String.IsNullOrEmpty(saved)&&(Text(prior,"python_selection")=="external-explicit"||Path.GetFullPath(saved).StartsWith(ManagedRoot.TrimEnd('\\')+"\\",StringComparison.OrdinalIgnoreCase)))python=saved;}catch{}
            if(installPrivate)python=ManagedTools.Install(ManagedRoot,Console.WriteLine,CancellationToken.None);
            if(check){SetupReport r=CheckDefinitions(Definitions(),python);r.user_choice="unattended: advanced tools may remain pending";Save(r,report);return r.core_ready?0:3;}
            Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
            using(DependencyWindow window=new DependencyWindow(report,python)) {
                DialogResult answer=owner==0?window.ShowDialog():window.ShowDialog(new SetupOwner(new IntPtr(owner)));
                return answer==DialogResult.OK?0:2;
            }
        } catch(Exception e) {if(!check && !self)MessageBox.Show(e.Message,"MBANI learning tools",MessageBoxButtons.OK,MessageBoxIcon.Error);return 4;}
        finally {StopProbes();}
    }
}
internal sealed class SetupOwner:IWin32Window {private IntPtr value;internal SetupOwner(IntPtr handle){value=handle;}public IntPtr Handle{get{return value;}}}
internal sealed class ManagedInstallWindow:Form {
    private readonly CancellationTokenSource cancel=new CancellationTokenSource();
    private readonly TextBox log=new TextBox();private readonly Button stop=new Button();private bool running=true;
    internal string SelectedPython;
    internal ManagedInstallWindow() {
        Text="Prepare private Academy tools";ClientSize=new Size(800,460);StartPosition=FormStartPosition.CenterParent;
        Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);Font=new Font("Segoe UI",10);
        Label intro=new Label{Text="Downloads and configuration stay in this Academy folder:\n"+LearningTools.ManagedRoot+"\nScientific packages and free desktop tools may need several GB. Interrupted downloads can be retried.",Location=new Point(18,15),Size=new Size(765,85)};Controls.Add(intro);
        log.Multiline=true;log.ReadOnly=true;log.ScrollBars=ScrollBars.Vertical;log.Location=new Point(18,105);log.Size=new Size(765,285);Controls.Add(log);
        stop.Text="Cancel download";stop.Location=new Point(565,405);stop.Size=new Size(215,38);Controls.Add(stop);
        stop.Click+=delegate{if(running){cancel.Cancel();stop.Enabled=false;log.AppendText("\r\nCancelling; keeping downloaded files for retry…\r\n");}else Close();};
        FormClosing+=delegate(object sender,FormClosingEventArgs e){if(running){e.Cancel=true;cancel.Cancel();stop.Enabled=false;}};
        SetupBrand.Apply(this);SetupBrand.Primary(stop);
        Shown+=delegate{
            BackgroundWorker work=new BackgroundWorker();work.WorkerReportsProgress=true;
            work.ProgressChanged+=delegate(object sender,ProgressChangedEventArgs e){log.AppendText(Convert.ToString(e.UserState)+"\r\n");};
            work.DoWork+=delegate(object sender,DoWorkEventArgs e){e.Result=ManagedTools.Install(LearningTools.ManagedRoot,message=>work.ReportProgress(0,message),cancel.Token);};
            work.RunWorkerCompleted+=delegate(object sender,RunWorkerCompletedEventArgs e){
                running=false;stop.Enabled=true;stop.Text="Close";
                if(e.Error!=null){log.AppendText("\r\n"+e.Error.Message+"\r\nExisting applications and learner files were not replaced. Download private tools can resume this setup.\r\n");return;}
                SelectedPython=Convert.ToString(e.Result);DialogResult=DialogResult.OK;Close();
            };work.RunWorkerAsync();
        };
    }
    protected override void Dispose(bool disposing){if(disposing)cancel.Dispose();base.Dispose(disposing);}
}
internal sealed class DependencyWindow:Form {
    private readonly string reportPath;private string preferred;private SetupReport current;
    private readonly DataGridView grid=new DataGridView();private readonly Label status=new Label();
    private readonly ComboBox python=new ComboBox();private readonly Button again=new Button(),next=new Button();private readonly CheckBox coreOnly=new CheckBox();private Button browse;
    internal DependencyWindow(string report,string initialPython) {
        reportPath=report;preferred=initialPython;Text="MBANI Academy Setup — Learning tools";ClientSize=new Size(1000,670);MinimumSize=new Size(820,560);
        Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        StartPosition=FormStartPosition.CenterParent;Font=new Font("Segoe UI",10);BackColor=Color.FromArgb(247,247,245);
        Label title=new Label{Text="Prepare your learning tools",Font=new Font("Segoe UI",20,FontStyle.Bold),AutoSize=true,Location=new Point(18,15)};Controls.Add(title);
        Label intro=new Label{Text="Download private tools to prepare Python, scientific packages, VS Code, Git and Calc inside the Academy folder.\nDownloads need internet and may be large. Your system Python, PATH and other apps keep their existing settings.",Location=new Point(20,60),Size=new Size(960,48),Anchor=AnchorStyles.Top|AnchorStyles.Left|AnchorStyles.Right};Controls.Add(intro);
        python.Location=new Point(20,113);python.Size=new Size(690,29);python.Anchor=AnchorStyles.Top|AnchorStyles.Left|AnchorStyles.Right;python.DropDownStyle=ComboBoxStyle.DropDownList;Controls.Add(python);
        browse=Button("Choose Python…",725,110,250);browse.Anchor=AnchorStyles.Top|AnchorStyles.Right;
        browse.Click+=delegate{using(OpenFileDialog file=new OpenFileDialog{Filter="Python interpreter (python.exe)|python.exe",Title="Choose the full learning Python, not Academy runtime"})if(file.ShowDialog(this)==DialogResult.OK){preferred=file.FileName;RefreshTools();}};
        python.SelectionChangeCommitted+=delegate{if(python.SelectedItem!=null){preferred=python.SelectedItem.ToString();RefreshTools();}};
        grid.Location=new Point(20,153);grid.Size=new Size(955,375);grid.Anchor=AnchorStyles.Top|AnchorStyles.Bottom|AnchorStyles.Left|AnchorStyles.Right;
        grid.AllowUserToAddRows=false;grid.AllowUserToDeleteRows=false;grid.ReadOnly=true;grid.RowHeadersVisible=false;grid.AutoSizeColumnsMode=DataGridViewAutoSizeColumnsMode.Fill;grid.SelectionMode=DataGridViewSelectionMode.FullRowSelect;
        grid.Columns.Add("tool","Tool");grid.Columns.Add("state","Status");grid.Columns.Add("purpose","Used for");grid.Columns.Add("detail","Detected / next step");
        grid.Columns.Add(new DataGridViewButtonColumn{Name="official",HeaderText="Official source",Text="Open website",UseColumnTextForButtonValue=true});
        grid.Columns.Add(new DataGridViewButtonColumn{Name="open",HeaderText="Open private tool",UseColumnTextForButtonValue=false});
        grid.Columns[0].FillWeight=105;grid.Columns[1].FillWeight=60;grid.Columns[2].FillWeight=150;grid.Columns[3].FillWeight=190;grid.Columns[4].FillWeight=80;
        grid.CellContentClick+=delegate(object sender,DataGridViewCellEventArgs e){if(e.RowIndex>=0 && e.ColumnIndex>=4 && current!=null)try{ToolResult item=(ToolResult)grid.Rows[e.RowIndex].Tag;if(e.ColumnIndex==4)LearningTools.Official(item.url);else if(new string[]{"git","vscode","spreadsheet"}.Contains(item.id))LearningTools.OpenPrivateTool(item.id);}catch(Exception x){MessageBox.Show(this,x.Message,"Learning tool");}};Controls.Add(grid);
        status.Location=new Point(20,534);status.Size=new Size(955,48);status.Anchor=AnchorStyles.Bottom|AnchorStyles.Left|AnchorStyles.Right;Controls.Add(status);
        coreOnly.Text="Install the core only; leave the listed advanced learning tools pending";coreOnly.Location=new Point(20,584);coreOnly.Size=new Size(955,22);coreOnly.Anchor=AnchorStyles.Bottom|AnchorStyles.Left|AnchorStyles.Right;coreOnly.Checked=false;coreOnly.CheckedChanged+=delegate{UpdateContinuation();};Controls.Add(coreOnly);
        again.Text="Check again";again.Location=new Point(20,610);again.Size=new Size(145,40);again.Anchor=AnchorStyles.Bottom|AnchorStyles.Left;again.Click+=delegate{RefreshTools();};Controls.Add(again);
        Button download=Button("Download private tools",175,610,240);download.Anchor=AnchorStyles.Bottom|AnchorStyles.Left;
        download.Click+=delegate{if(!again.Enabled)return;using(ManagedInstallWindow install=new ManagedInstallWindow()){if(install.ShowDialog(this)==DialogResult.OK)preferred=install.SelectedPython;}RefreshTools();};
        Button cancel=Button("Cancel setup",425,610,115);cancel.Anchor=AnchorStyles.Bottom|AnchorStyles.Left;cancel.Click+=delegate{DialogResult=DialogResult.Cancel;Close();};
        next.Text="Checking…";next.Location=new Point(550,610);next.Size=new Size(425,40);next.Anchor=AnchorStyles.Bottom|AnchorStyles.Right;next.Enabled=false;
        next.Click+=delegate{if(current==null || !current.core_ready || (!current.advanced_ready && !coreOnly.Checked))return;current.user_choice=current.advanced_ready?"continue: all listed learning tools detected":"continue: core only; external learning tools explicitly pending";try{LearningTools.Save(current,reportPath);}catch(Exception error){MessageBox.Show(this,"The readiness report could not be saved: "+error.Message,"Learning tools",MessageBoxButtons.OK,MessageBoxIcon.Error);return;}DialogResult=DialogResult.OK;Close();};Controls.Add(next);
        SetupBrand.Apply(this);SetupBrand.Primary(download);SetupBrand.Primary(next);
        Shown+=delegate{RefreshTools();};
    }
    private Button Button(string text,int x,int y,int width){Button b=new Button{Text=text,Location=new Point(x,y),Size=new Size(width,40)};Controls.Add(b);return b;}
    private void UpdateContinuation(){if(current==null)return;int pending=current.tools.Count(x=>x.advanced && x.state!="ready");next.Enabled=again.Enabled && current.core_ready && (current.advanced_ready || coreOnly.Checked);next.Text=pending==0?"Continue to install Academy":coreOnly.Checked?"Install Academy ("+pending+" learning tools pending)":"Install missing tools, then Check again";}
    private void RefreshTools(){
        again.Enabled=false;next.Enabled=false;browse.Enabled=false;python.Enabled=false;status.Text="Checking installed tools locally. No downloads or installations are started…";
        BackgroundWorker work=new BackgroundWorker();work.DoWork+=delegate(object sender,DoWorkEventArgs e){e.Result=LearningTools.CheckDefinitions(LearningTools.Definitions(),preferred);};
        work.RunWorkerCompleted+=delegate(object sender,RunWorkerCompletedEventArgs e){
            if(IsDisposed)return;again.Enabled=true;browse.Enabled=true;python.Enabled=true;
            if(e.Error!=null){status.Text="Check could not finish: "+e.Error.Message;return;}
            current=(SetupReport)e.Result;grid.Rows.Clear();foreach(ToolResult item in current.tools){int row=grid.Rows.Add(item.title,item.state,item.purpose,item.detail,"Open website",new string[]{"git","vscode","spreadsheet"}.Contains(item.id)?"Open":"");grid.Rows[row].Tag=item;}
            python.Items.Clear();foreach(string path in LearningTools.LastCandidates)python.Items.Add(path);
            if(current.selected_python!=null)python.SelectedItem=current.selected_python;
            int pending=current.tools.Count(x=>x.advanced && x.state!="ready");
            status.Text=(current.core_ready?"Academy core prerequisites detected. ":"A core prerequisite is missing; use its official link and recheck. ")+
                (pending==0?"All listed learning tools detected.":pending+" advanced learning tools remain pending. Choose Download private tools to prepare them here.")+"\nPython packages are checked in the selected environment. Other apps retain their own settings.";
            UpdateContinuation();
        };work.RunWorkerAsync();
    }
}
