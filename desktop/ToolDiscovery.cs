using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Threading;
using System.Web.Script.Serialization;
using Microsoft.Win32;

internal sealed class DiscoveredTool {
    public string path, source, type;
}

internal sealed class ToolInventory {
    internal readonly List<string> Python = new List<string>();
    internal readonly Dictionary<string,List<string>> Applications = new Dictionary<string,List<string>> {
        {"git",new List<string>()}, {"vscode",new List<string>()}, {"spreadsheet",new List<string>()}
    };
    internal readonly List<DiscoveredTool> Candidates = new List<DiscoveredTool>();
    internal readonly List<string> SearchRoots = new List<string>();
    internal int DirectoriesChecked;
    internal bool Truncated;
}

// Discovery is read-only. Finding a file is not a readiness claim: the checker
// subsequently probes the selected Python and validates application versions.
// No discovered executable, launcher, installer or environment manager is run
// here. In particular, a Python-manager alias cannot trigger an installation.
internal static class ToolDiscovery {
    internal const int MaximumDirectories = 4000;
    internal const int MaximumDepth = 4;
    internal const int MaximumCandidatesPerType = 64;
    private const int MaximumChildren = 160;
    private const int MaximumMilliseconds = 20000;

    private sealed class Folder {
        internal string path, source;
        internal int depth;
    }
    private sealed class Search {
        internal readonly ToolInventory result = new ToolInventory();
        internal readonly HashSet<string> files = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        internal readonly HashSet<string> directories = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        internal readonly Queue<Folder> pending = new Queue<Folder>();
        internal readonly Stopwatch elapsed = Stopwatch.StartNew();
        internal readonly CancellationToken token;
        internal readonly Action<string> progress;
        internal readonly int depthLimit, directoryLimit;
        internal Search(CancellationToken value,Action<string> report,int depth,int budget) {
            token=value;progress=report;depthLimit=depth;directoryLimit=budget;
        }
        internal bool Continue() {
            token.ThrowIfCancellationRequested();
            if(elapsed.ElapsedMilliseconds>=MaximumMilliseconds || result.DirectoriesChecked>=directoryLimit) {
                result.Truncated=true;return false;
            }
            return true;
        }
        internal void File(string type,string candidate,string source) {
            token.ThrowIfCancellationRequested();
            if(elapsed.ElapsedMilliseconds>=MaximumMilliseconds){result.Truncated=true;return;}
            string path=SafePath(candidate);
            if(path==null || !UsableFile(path,type=="python") || !files.Add(type+"|"+path))return;
            List<string> targets=type=="python"?result.Python:result.Applications[type];
            if(targets.Count>=MaximumCandidatesPerType){result.Truncated=true;return;}
            targets.Add(path);result.Candidates.Add(new DiscoveredTool{path=path,type=type,source=source});
        }
        internal void Root(string folder,string source) {
            token.ThrowIfCancellationRequested();
            if(elapsed.ElapsedMilliseconds>=MaximumMilliseconds || result.SearchRoots.Count>=directoryLimit){result.Truncated=true;return;}
            string path=SafePath(folder);
            if(path==null || !PhysicalDirectory(path) || !directories.Add(path))return;
            result.SearchRoots.Add(path);pending.Enqueue(new Folder{path=path,source=source,depth=0});
        }
        internal void Inspect(string folder,string source) {
            string[] python={"python.exe",@"Scripts\python.exe",@"bin\python.exe",@"tools\python.exe",@".venv\Scripts\python.exe",@"venv\Scripts\python.exe",@"env\Scripts\python.exe"};
            foreach(string relative in python)File("python",Path.Combine(folder,relative),source);
            foreach(string relative in new string[]{"Code.exe",@"Microsoft VS Code\Code.exe"})File("vscode",Path.Combine(folder,relative),source);
            foreach(string relative in new string[]{"git.exe",@"cmd\git.exe",@"bin\git.exe",@"Git\cmd\git.exe"})File("git",Path.Combine(folder,relative),source);
            foreach(string relative in new string[]{"EXCEL.EXE","scalc.exe","soffice.exe","LibreOfficeCalcPortable.exe",@"program\scalc.exe",@"program\soffice.exe",@"root\Office16\EXCEL.EXE",@"Office16\EXCEL.EXE"})File("spreadsheet",Path.Combine(folder,relative),source);
        }
        internal void Walk() {
            while(pending.Count>0 && Continue()) {
                Folder folder=pending.Dequeue();result.DirectoriesChecked++;
                if(progress!=null && (result.DirectoriesChecked==1 || result.DirectoriesChecked%150==0))
                    progress("Looking for existing tools: "+result.DirectoriesChecked+" folders checked.");
                Inspect(folder.path,folder.source);
                if(folder.depth>=depthLimit)continue;
                try {
                    int children=0;
                    foreach(string child in Directory.EnumerateDirectories(folder.path)) {
                        if(!Continue())break;
                        if(children++>=MaximumChildren){result.Truncated=true;break;}
                        if(SkipName(Path.GetFileName(child)) || !PhysicalDirectory(child) || !directories.Add(child))continue;
                        pending.Enqueue(new Folder{path=child,source=folder.source,depth=folder.depth+1});
                    }
                } catch(UnauthorizedAccessException) { } catch(IOException) { } catch(System.Security.SecurityException) { }
            }
            if(pending.Count>0)result.Truncated=true;
        }
    }

    internal static ToolInventory Scan(string preferred,string managedRoot,IEnumerable<string> extraRoots,CancellationToken token,Action<string> progress) {
        Search search=new Search(token,progress,MaximumDepth,MaximumDirectories);
        search.File("python",preferred,"Saved selection");
        if(!String.IsNullOrEmpty(managedRoot)) {
            search.File("python",Path.Combine(managedRoot,@"science\Scripts\python.exe"),"Academy private environment");
            search.Root(managedRoot,"Academy private tools");
        }
        foreach(string value in (Environment.GetEnvironmentVariable("PATH")??"").Split(';').Take(256)) {
            token.ThrowIfCancellationRequested();string folder=SafePath(value);
            if(folder!=null && PhysicalDirectory(folder)) {
                search.Inspect(folder,"PATH");
                string name=Path.GetFileName(folder);
                if(new string[]{"bin","Scripts","cmd"}.Contains(name,StringComparer.OrdinalIgnoreCase)) {
                    DirectoryInfo parent=Directory.GetParent(folder);
                    if(parent!=null){search.File("python",Path.Combine(parent.FullName,"python.exe"),"Parent of PATH tools folder");search.File("vscode",Path.Combine(parent.FullName,"Code.exe"),"Parent of PATH tools folder");}
                }
            }
        }
        foreach(string variable in new string[]{"VIRTUAL_ENV","CONDA_PREFIX","WORKON_HOME","PYENV_ROOT","UV_PYTHON_INSTALL_DIR"})search.Root(Environment.GetEnvironmentVariable(variable),variable);
        RegistryInventory(search);
        string home=Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
        string local=Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
        ReadCondaList(search,Path.Combine(home,@".conda\environments.txt"));
        // User-selected roots precede broad conventional locations, so a
        // bounded scan still honours the user's unusual installation folder.
        if(extraRoots!=null)foreach(string folder in extraRoots.Take(32))search.Root(folder,"Selected search folder");
        foreach(string relative in new string[]{"miniconda3","anaconda3","miniforge3","mambaforge",".virtualenvs",".venvs","venvs","Envs","Projects",@"source\repos",@"Documents\Python",@"Documents\apps",@".pyenv\pyenv-win\versions","Tools","Apps","PortableApps"})search.Root(Path.Combine(home,relative),"User tools and environments");
        string documents=Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments);
        foreach(string name in new string[]{"Python","apps","projects"})if(!String.IsNullOrEmpty(documents))search.Root(Path.Combine(documents,name),"Redirected documents projects");
        foreach(string folder in new string[]{Path.Combine(local,"Programs"),Path.Combine(local,"Python"),Path.Combine(local,@"uv\python"),Path.Combine(local,@"pypoetry\Cache\virtualenvs"),Path.Combine(local,@"Microsoft\WinGet\Packages"),Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.CommonApplicationData),"miniconda3")})search.Root(folder,"Installed application folders");
        FixedDriveRoots(search);
        search.Walk();
        if(progress!=null)progress("Found "+search.result.Python.Count+" Python environments and "+search.result.Applications.Values.Sum(x=>x.Count)+" application locations. "+(search.result.Truncated?"Use Search another folder for locations outside this bounded scan.":"Existing installations were not changed."));
        return search.result;
    }
    internal static List<string> FindPython(string preferred,string managedRoot,IEnumerable<string> extraRoots,CancellationToken token) {
        return Scan(preferred,managedRoot,extraRoots,token,null).Python;
    }
    internal static Dictionary<string,List<string>> FindApplications(string managedRoot,IEnumerable<string> extraRoots,CancellationToken token) {
        return Scan(null,managedRoot,extraRoots,token,null).Applications;
    }
    private static bool SkipName(string name) {
        return new string[]{"Windows","WinSxS","System32","SysWOW64","WindowsApps","$Recycle.Bin","System Volume Information","Recovery",".git","node_modules","site-packages","__pycache__",".desktop-build",".wrangler"}.Contains(name,StringComparer.OrdinalIgnoreCase);
    }
    private static string SafePath(string value) {
        if(String.IsNullOrWhiteSpace(value))return null;
        try {
            value=Environment.ExpandEnvironmentVariables(value.Trim().Trim('"'));
            if(!Path.IsPathRooted(value) || value.StartsWith(@"\\",StringComparison.Ordinal))return null;
            string path=Path.GetFullPath(value).TrimEnd(Path.DirectorySeparatorChar,Path.AltDirectorySeparatorChar);
            if(path.Length==2 && path[1]==':')path+="\\";
            return path;
        } catch(ArgumentException) { } catch(NotSupportedException) { } catch(PathTooLongException) { }
        return null;
    }
    private static bool PhysicalDirectory(string path) {
        try {
            if(!Directory.Exists(path) || path.IndexOf(@"\Microsoft\WindowsApps\",StringComparison.OrdinalIgnoreCase)>=0 || SkipName(Path.GetFileName(path)))return false;
            return NoReparseAncestors(path);
        } catch(UnauthorizedAccessException) { } catch(IOException) { } catch(System.Security.SecurityException) { }
        return false;
    }
    private static bool NoReparseAncestors(string path) {
        string current=path;
        while(!String.IsNullOrEmpty(current)) {
            if((System.IO.File.GetAttributes(current)&FileAttributes.ReparsePoint)!=0)return false;
            DirectoryInfo parent=Directory.GetParent(current);current=parent==null?null:parent.FullName;
        }
        return true;
    }
    private static bool UsableFile(string path,bool python) {
        try {
            if(path.IndexOf(@"\WindowsApps\",StringComparison.OrdinalIgnoreCase)>=0 || !System.IO.File.Exists(path) || new FileInfo(path).Length==0 || !NoReparseAncestors(path))return false;
            if(!String.Equals(Path.GetExtension(path),".exe",StringComparison.OrdinalIgnoreCase))return false;
            if(python) {
                string directory=Path.GetDirectoryName(path);
                string managerAliases=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),@"Python\bin");
                if(String.Equals(directory,managerAliases,StringComparison.OrdinalIgnoreCase) ||
                    directory.EndsWith(@"\Python\bin",StringComparison.OrdinalIgnoreCase) ||
                    path.IndexOf(@"\Lib\venv\scripts\nt\",StringComparison.OrdinalIgnoreCase)>=0)return false;
            }
            if(python && Directory.EnumerateFiles(Path.GetDirectoryName(path),"python*._pth").Any())return false;
            return true;
        } catch(UnauthorizedAccessException) { } catch(IOException) { } catch(System.Security.SecurityException) { }
        return false;
    }
    private static string RegistryExecutable(string raw) {
        if(String.IsNullOrWhiteSpace(raw))return null;
        raw=raw.Trim();
        if(raw.StartsWith("\"",StringComparison.Ordinal)) {
            int end=raw.IndexOf('"',1);return end>1?SafePath(raw.Substring(1,end-1)):null;
        }
        int executable=raw.IndexOf(".exe",StringComparison.OrdinalIgnoreCase);
        return executable<0?null:SafePath(raw.Substring(0,executable+4));
    }
    private static void RegistryInventory(Search search) {
        foreach(RegistryHive hive in new RegistryHive[]{RegistryHive.CurrentUser,RegistryHive.LocalMachine})
            foreach(RegistryView view in new RegistryView[]{RegistryView.Registry64,RegistryView.Registry32}) {
                search.token.ThrowIfCancellationRequested();
                try { using(RegistryKey registry=RegistryKey.OpenBaseKey(hive,view)) {
                    using(RegistryKey python=registry.OpenSubKey(@"Software\Python"))if(python!=null)foreach(string company in python.GetSubKeyNames().Take(32))
                        using(RegistryKey vendor=python.OpenSubKey(company))if(vendor!=null)foreach(string tag in vendor.GetSubKeyNames().Take(64))
                            using(RegistryKey install=vendor.OpenSubKey(tag+@"\InstallPath"))if(install!=null) {
                                search.File("python",RegistryExecutable(Convert.ToString(install.GetValue("ExecutablePath"))),"Registered Python: "+company+"/"+tag);
                                search.Root(Convert.ToString(install.GetValue(null)),"Registered Python: "+company+"/"+tag);
                            }
                    foreach(string name in new string[]{"Code.exe","git.exe","EXCEL.EXE","scalc.exe","soffice.exe"})
                        using(RegistryKey key=registry.OpenSubKey(@"Software\Microsoft\Windows\CurrentVersion\App Paths\"+name))if(key!=null)
                            search.File(name=="Code.exe"?"vscode":name=="git.exe"?"git":"spreadsheet",RegistryExecutable(Convert.ToString(key.GetValue(null))),"Registered application");
                    using(RegistryKey uninstall=registry.OpenSubKey(@"Software\Microsoft\Windows\CurrentVersion\Uninstall"))if(uninstall!=null)foreach(string keyName in uninstall.GetSubKeyNames().Take(1200)) {
                        if(!search.Continue())break;
                        using(RegistryKey item=uninstall.OpenSubKey(keyName))if(item!=null) {
                            string name=Convert.ToString(item.GetValue("DisplayName"))??"";
                            string lower=name.ToLowerInvariant();
                            if(!new string[]{"python","anaconda","miniconda","miniforge","winpython","visual studio code","libreoffice","microsoft 365","microsoft office","git"}.Any(x=>lower.Contains(x)))continue;
                            search.Root(Convert.ToString(item.GetValue("InstallLocation")),"Installed: "+name);
                            string executable=RegistryExecutable(Convert.ToString(item.GetValue("DisplayIcon")));
                            if(executable==null)continue;
                            string file=Path.GetFileName(executable);
                            if(String.Equals(file,"python.exe",StringComparison.OrdinalIgnoreCase))search.File("python",executable,"Installed: "+name);
                            else if(String.Equals(file,"Code.exe",StringComparison.OrdinalIgnoreCase))search.File("vscode",executable,"Installed: "+name);
                            else if(String.Equals(file,"git.exe",StringComparison.OrdinalIgnoreCase))search.File("git",executable,"Installed: "+name);
                            else if(new string[]{"EXCEL.EXE","scalc.exe","soffice.exe","LibreOfficeCalcPortable.exe"}.Contains(file,StringComparer.OrdinalIgnoreCase))search.File("spreadsheet",executable,"Installed: "+name);
                        }
                    }
                } } catch(UnauthorizedAccessException) { } catch(IOException) { } catch(System.Security.SecurityException) { }
            }
    }
    private static void ReadCondaList(Search search,string path) {
        try {
            if(!System.IO.File.Exists(path) || !NoReparseAncestors(path))return;
            using(StreamReader reader=new StreamReader(path))for(int i=0;i<256&&!reader.EndOfStream;i++) {
                search.token.ThrowIfCancellationRequested();string line=reader.ReadLine();
                if(line!=null && line.Length<4096)search.Root(line,"Conda environment list");
            }
        } catch(UnauthorizedAccessException) { } catch(IOException) { } catch(System.Security.SecurityException) { }
    }
    private static void FixedDriveRoots(Search search) {
        foreach(DriveInfo drive in DriveInfo.GetDrives()) {
            search.token.ThrowIfCancellationRequested();
            try {
                if(drive.DriveType!=DriveType.Fixed || !drive.IsReady)continue;
                int children=0;
                foreach(string folder in Directory.EnumerateDirectories(drive.RootDirectory.FullName)) {
                    if(children++>=256 || !search.Continue())break;
                    string name=Path.GetFileName(folder).ToLowerInvariant();
                    if(new string[]{"python","anaconda","miniconda","miniforge","winpython","vscode","git","libreoffice","portableapps"}.Any(x=>name.StartsWith(x,StringComparison.Ordinal)) || new string[]{"tools","apps","software","programs","dev","development","environments","envs","venvs"}.Contains(name))search.Root(folder,"Tool folders on "+drive.Name);
                }
            } catch(UnauthorizedAccessException) { } catch(IOException) { } catch(System.Security.SecurityException) { }
        }
    }
    internal static int SelfTest(string report) {
        string area=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),"MBANI-App-Tests","discovery-"+Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(area);List<string> checks=new List<string>();
        Action<bool,string> require=delegate(bool condition,string name){if(!condition)throw new Exception(name);checks.Add(name);};
        Action<string> fixture=delegate(string relative){string p=Path.Combine(area,relative);Directory.CreateDirectory(Path.GetDirectoryName(p));System.IO.File.WriteAllBytes(p,new byte[]{77,90,1,0});};
        fixture(@"project\.venv\Scripts\python.exe");fixture(@"science\python.exe");fixture(@"embedded\python.exe");System.IO.File.WriteAllText(Path.Combine(area,@"embedded\python313._pth"),"python313.zip");
        fixture(@"Microsoft\WindowsApps\python.exe");fixture(@"Python\bin\python.exe");fixture(@"full\Lib\venv\scripts\nt\python.exe");fixture(@"editor\Code.exe");fixture(@"version-control\cmd\git.exe");fixture(@"office\program\scalc.exe");fixture(@"office2\EXCEL.EXE");
        string sentinel=Path.Combine(area,"keep.txt");System.IO.File.WriteAllText(sentinel,"existing data");DateTime changed=System.IO.File.GetLastWriteTimeUtc(sentinel);
        Search search=new Search(CancellationToken.None,null,MaximumDepth,MaximumDirectories);search.Root(area,"Fixture selected folder");search.Root(area.ToUpperInvariant(),"Duplicate root");search.Walk();
        require(search.result.Python.Count==2,"Full and virtual-environment Python files found in selected folder");
        require(!search.result.Python.Any(p=>p.Contains("embedded")),"Embedded core runtime cannot satisfy external Python discovery");
        require(!search.result.Python.Any(p=>p.Contains("WindowsApps")),"Store aliases are excluded without executing them");
        require(!search.result.Python.Any(p=>p.EndsWith(@"\Python\bin\python.exe",StringComparison.OrdinalIgnoreCase)),"Install-manager aliases are excluded to prevent automatic downloads during probing");
        require(!UsableFile(Path.Combine(area,@"full\Lib\venv\scripts\nt\python.exe"),true),"Unconfigured venv template redirectors are excluded");
        require(search.result.Applications["vscode"].Count==1&&search.result.Applications["git"].Count==1&&search.result.Applications["spreadsheet"].Count==2,"Existing editor, Git, Calc and Excel locations found");
        require(search.result.SearchRoots.Count==1,"Search roots are de-duplicated case-insensitively");
        require(search.result.Candidates.All(c=>c.source=="Fixture selected folder"&&!String.IsNullOrEmpty(c.type)),"Every discovery records location, source and tool type");
        require(RegistryExecutable("\""+Path.Combine(area,@"editor\Code.exe")+"\",0")==Path.Combine(area,@"editor\Code.exe"),"Quoted registered executable paths are parsed without running commands");
        require(SafePath(@"\\unavailable-server\tools")==null,"Default discovery does not traverse unavailable network shares");
        Search bounded=new Search(CancellationToken.None,null,0,MaximumDirectories);bounded.Root(area,"Bounded fixture");bounded.Walk();require(bounded.result.Python.Count==0,"Search depth limit is respected");
        Search budget=new Search(CancellationToken.None,null,MaximumDepth,1);budget.Root(area,"Budget fixture");budget.Walk();require(budget.result.DirectoriesChecked==1&&budget.result.Truncated,"Directory budget stops further traversal");
        CancellationTokenSource cancellation=new CancellationTokenSource();cancellation.Cancel();bool cancelled=false;try{new Search(cancellation.Token,null,MaximumDepth,MaximumDirectories).Root(area,"Cancelled");}catch(OperationCanceledException){cancelled=true;}require(cancelled,"Cancellation stops discovery before reading folders");cancellation.Dispose();
        require(System.IO.File.ReadAllText(sentinel)=="existing data"&&System.IO.File.GetLastWriteTimeUtc(sentinel)==changed,"Discovery leaves existing files and timestamps unchanged");
        string target=Path.GetFullPath(report);Directory.CreateDirectory(Path.GetDirectoryName(target));System.IO.File.WriteAllText(target,new JavaScriptSerializer().Serialize(new{passed=true,checks=checks,area=area,executables_started=false,existing_installations_modified=false}));
        return 0;
    }
}
