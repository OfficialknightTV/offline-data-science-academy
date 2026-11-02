using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Net;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;

// Only this explicitly owned tree is mutated. Nothing is registered with the
// machine, added to its PATH, or installed into an existing Python environment.
internal static class ManagedTools {
    private const string Marker = ".academy-tools-root.json";
    private const string Product = "MBANI Academy private learning tools";
    private static readonly JavaScriptSerializer Json = new JavaScriptSerializer();
    private static readonly string Root = AppDomain.CurrentDomain.BaseDirectory;

    private sealed class Archive {
        public string id {get;set;} public string version {get;set;} public string url {get;set;}
        public string sha256 {get;set;} public long bytes {get;set;} public string kind {get;set;}
        public string folder {get;set;} public string executable {get;set;}
    }
    private sealed class Manifest { public int version {get;set;} public List<Archive> archives {get;set;} }

    private static bool Same(string a,string b) { return String.Equals(a,b,StringComparison.OrdinalIgnoreCase); }
    private static void Log(Action<string> progress,string value) { if(progress!=null)progress(value); }
    private static void NoLinks(string path) {
        string current=Path.GetFullPath(path);
        while(!String.IsNullOrEmpty(current)) {
            if((Directory.Exists(current)||File.Exists(current)) && (File.GetAttributes(current)&FileAttributes.ReparsePoint)!=0)
                throw new IOException("Choose a physical Academy tools folder, without links or junctions: "+current);
            DirectoryInfo parent=Directory.GetParent(current);current=parent==null?null:parent.FullName;
        }
    }
    private static string Inside(string root,string relative) {
        if(String.IsNullOrEmpty(relative)||Path.IsPathRooted(relative)||relative.IndexOf(':')>=0)
            throw new InvalidDataException("A managed package contains an invalid relative path.");
        string target=Path.GetFullPath(Path.Combine(root,relative.Replace('/',Path.DirectorySeparatorChar)));
        if(!target.StartsWith(root.TrimEnd('\\')+"\\",StringComparison.OrdinalIgnoreCase))
            throw new InvalidDataException("A managed package path escapes its folder.");
        NoLinks(target);return target;
    }
    internal static string NormalizeRoot(string toolsRoot) {
        if(String.IsNullOrWhiteSpace(toolsRoot)||!Path.IsPathRooted(toolsRoot))throw new ArgumentException("Choose an absolute Academy tools folder.");
        string path=Path.GetFullPath(toolsRoot).TrimEnd(Path.DirectorySeparatorChar,Path.AltDirectorySeparatorChar);
        string drive=Path.GetPathRoot(path).TrimEnd('\\');
        if(Same(path,drive)||Same(path,Environment.GetFolderPath(Environment.SpecialFolder.UserProfile))||
            Same(path,Environment.GetFolderPath(Environment.SpecialFolder.Windows))||File.Exists(path))
            throw new ArgumentException("Choose a separate Academy tools subfolder, not a drive, home or Windows folder.");
        NoLinks(path);
        if(Directory.Exists(path)&&Directory.EnumerateFileSystemEntries(path).Any()) {
            string marker=Path.Combine(path,Marker);
            if(!File.Exists(marker))throw new IOException("That folder already contains unrelated files. Choose a new, empty Academy tools folder.");
            Dictionary<string,object> owner=Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(marker));
            if(!owner.ContainsKey("product")||Convert.ToString(owner["product"])!=Product||
                !owner.ContainsKey("tools_root")||!Same(Convert.ToString(owner["tools_root"]),path))
                throw new IOException("The Academy tools ownership marker does not match this folder.");
        }
        return path;
    }
    private static Manifest Definitions() {
        Manifest document=Json.Deserialize<Manifest>(File.ReadAllText(Path.Combine(Root,"private-tools.json")));
        if(document==null||document.version!=1||document.archives==null||document.archives.Count<1)
            throw new InvalidDataException("The private learning tools catalogue is incomplete.");
        foreach(Archive item in document.archives) {
            Uri uri;
            if(!Uri.TryCreate(item.url,UriKind.Absolute,out uri)||uri.Scheme!="https"||!String.IsNullOrEmpty(uri.UserInfo)||
                item.bytes<=0||item.bytes>2147483648L||String.IsNullOrEmpty(item.sha256)||item.sha256.Length!=64||
                !item.sha256.All(c=>Uri.IsHexDigit(c))||!(item.kind=="zip"||item.kind=="portableapps")||
                String.IsNullOrEmpty(item.id)||!item.id.All(c=>Char.IsLetterOrDigit(c)||c=='-'))
                throw new InvalidDataException("A private tool download is not a pinned HTTPS package.");
            // Validate relative destinations even before any filesystem writes.
            Inside(Path.Combine(Path.GetTempPath(),"mbani-path-check"),item.folder);
            Inside(Path.Combine(Path.GetTempPath(),"mbani-path-check"),item.executable);
        }
        if(document.archives.Select(x=>x.id).Distinct().Count()!=document.archives.Count)
            throw new InvalidDataException("The private tools catalogue has repeated entries.");
        return document;
    }
    private static void AtomicJson(string path,object value) {
        NoLinks(path);string temp=path+".new";NoLinks(temp);
        File.WriteAllText(temp,Json.Serialize(value),new UTF8Encoding(false));
        if(File.Exists(path))File.Replace(temp,path,null);else File.Move(temp,path);
    }
    internal static Dictionary<string,string> Paths(string toolsRoot) {
        string path=NormalizeRoot(toolsRoot);Dictionary<string,string> result=new Dictionary<string,string>{{"tools_root",path},{"python",null},{"vscode",null},{"git",null},{"spreadsheet",null}};
        string state=Path.Combine(path,"private-tools-state.json");NoLinks(state);
        if(File.Exists(state)) {
            Dictionary<string,string> saved=Json.Deserialize<Dictionary<string,string>>(File.ReadAllText(state));
            if(saved.ContainsKey("tools_root")&&Same(saved["tools_root"],path))foreach(string key in new string[]{"python","vscode","git","spreadsheet"}) {
                string value;
                if(saved.TryGetValue(key,out value)&&!String.IsNullOrEmpty(value)&&Path.IsPathRooted(value)&&
                    Path.GetFullPath(value).StartsWith(path+"\\",StringComparison.OrdinalIgnoreCase)&&File.Exists(value)) {
                    NoLinks(value);result[key]=value;
                }
            }
        }
        if(String.IsNullOrEmpty(result["python"])) {string candidate=Inside(path,@"science\Scripts\python.exe");if(File.Exists(candidate))result["python"]=candidate;}
        foreach(Archive item in Definitions().archives)if(item.id!="python"&&(!result.ContainsKey(item.id)||String.IsNullOrEmpty(result[item.id]))) {
            string executable=Inside(Inside(path,item.folder),item.executable);if(File.Exists(executable))result[item.id]=executable;
        }
        return result;
    }
    private static string Digest(string path) { using(SHA256 hash=SHA256.Create())using(FileStream input=File.OpenRead(path))return BitConverter.ToString(hash.ComputeHash(input)).Replace("-","").ToLowerInvariant(); }
    private static bool Verified(string path,Archive item) { return File.Exists(path)&&new FileInfo(path).Length==item.bytes&&Same(Digest(path),item.sha256); }

    private sealed class OwnedResponse : IDisposable {
        internal HttpWebResponse Value;private CancellationTokenRegistration registration;
        internal OwnedResponse(HttpWebResponse response,CancellationTokenRegistration abort){Value=response;registration=abort;}
        public void Dispose(){if(Value!=null){Value.Dispose();Value=null;}registration.Dispose();}
    }
    private static OwnedResponse Response(Uri address,long start,CancellationToken token) {
        for(int redirects=0;redirects<8;redirects++) {
            token.ThrowIfCancellationRequested();if(address.Scheme!="https")throw new InvalidDataException("A download redirect did not use HTTPS.");
            HttpWebRequest request=(HttpWebRequest)WebRequest.Create(address);request.AllowAutoRedirect=false;
            request.Timeout=30000;request.ReadWriteTimeout=30000;request.UserAgent="MBANI-Academy-Private-Setup";
            if(start>0)request.AddRange(start);
            HttpWebResponse response;CancellationTokenRegistration registration=token.Register(request.Abort);
            try{response=(HttpWebResponse)request.GetResponse();}catch{registration.Dispose();throw;}
            int code=(int)response.StatusCode;
            if(code>=300&&code<400) {string location=response.Headers["Location"];response.Dispose();registration.Dispose();if(String.IsNullOrEmpty(location))throw new IOException("Download redirect has no destination.");address=new Uri(address,location);continue;}
            return new OwnedResponse(response,registration);
        }
        throw new IOException("Too many package download redirects.");
    }
    private static string Download(Archive item,string cache,Action<string> progress,CancellationToken token) {
        string file=Inside(cache,item.id+"-"+item.sha256.Substring(0,16)+(item.kind=="zip"?".zip":".paf.exe"));
        if(Verified(file,item)){Log(progress,item.id+": verified cached download.");return file;}
        string part=file+".part";NoLinks(part);
        if(File.Exists(file))File.Delete(file);
        Exception last=null;
        for(int attempt=0;attempt<3;attempt++) {
            token.ThrowIfCancellationRequested();
            try {
                if(File.Exists(part)&&new FileInfo(part).Length>=item.bytes) {
                    if(Verified(part,item)){File.Move(part,file);return file;}File.Delete(part);
                }
                long start=File.Exists(part)?new FileInfo(part).Length:0;
                Log(progress,item.id+": downloading "+item.version+(start>0?" (resuming)":"")+"…");
                using(OwnedResponse owned=Response(new Uri(item.url),start,token)) {
                    HttpWebResponse response=owned.Value;
                    bool resumed=response.StatusCode==HttpStatusCode.PartialContent&&start>0;
                    if(resumed&&!(response.Headers["Content-Range"]??"").StartsWith("bytes "+start+"-",StringComparison.OrdinalIgnoreCase))throw new IOException("The server returned an unexpected resume range.");
                    using(Stream input=response.GetResponseStream())CopyDownload(input,part,resumed?start:0,item.bytes,progress,token,item.id);
                }
                token.ThrowIfCancellationRequested();if(!Verified(part,item))throw new InvalidDataException("Package verification failed for "+item.id+". The download was not installed.");token.ThrowIfCancellationRequested();
                File.Move(part,file);Log(progress,item.id+": SHA-256 verified.");return file;
            } catch(Exception error) {
                if(token.IsCancellationRequested)throw new OperationCanceledException(token);
                if(!(error is IOException)&&!(error is WebException)&&!(error is InvalidDataException))throw;
                last=error;Log(progress,item.id+": download interrupted; cached bytes retained. "+error.Message);
                if(attempt<2&&token.WaitHandle.WaitOne((attempt+1)*1000))token.ThrowIfCancellationRequested();
            }
        }
        throw new IOException("Download could not finish for "+item.id+". Retry to resume the saved download.",last);
    }
    private static void CopyDownload(Stream input,string part,long start,long expected,Action<string> progress,CancellationToken token,string label) {
        NoLinks(part);long total=start,lastShown=start;DateTime nextUpdate=DateTime.UtcNow.AddSeconds(3);
        if(start>0&&(!File.Exists(part)||new FileInfo(part).Length!=start))throw new IOException("The cached partial download changed before resuming.");
        using(FileStream output=new FileStream(part,start>0?FileMode.Append:FileMode.Create,FileAccess.Write,FileShare.None)) {
            byte[] buffer=new byte[131072];int count;
            while((count=input.Read(buffer,0,buffer.Length))>0) {
                token.ThrowIfCancellationRequested();total+=count;if(total>expected)throw new IOException("The package is larger than its pinned download size.");output.Write(buffer,0,count);
                if(total-lastShown>=4*1024*1024||DateTime.UtcNow>=nextUpdate){Log(progress,label+": "+(total*100/expected)+"% ("+(total/1024)+" KB of "+(expected/1024)+" KB)");lastShown=total;nextUpdate=DateTime.UtcNow.AddSeconds(3);}
            }
        }
    }
    private static void Extract(string archive,string stage,CancellationToken token) {
        long total=0;using(FileStream file=File.OpenRead(archive))using(ZipArchive zip=new ZipArchive(file,ZipArchiveMode.Read)) {
            if(zip.Entries.Count>50000)throw new InvalidDataException("Package contains too many entries.");
            foreach(ZipArchiveEntry entry in zip.Entries) {
                token.ThrowIfCancellationRequested();
                if(((entry.ExternalAttributes>>16)&0xF000)==0xA000||(entry.ExternalAttributes&(int)FileAttributes.ReparsePoint)!=0)
                    throw new InvalidDataException("Links are not permitted in a private tools package.");
                string target=Inside(stage,entry.FullName);
                if(entry.FullName.EndsWith("/")||entry.FullName.EndsWith("\\")){Directory.CreateDirectory(target);continue;}
                total+=entry.Length;if(total>8L*1024*1024*1024||entry.Length>2L*1024*1024*1024)throw new InvalidDataException("Package expanded beyond the permitted size.");
                Directory.CreateDirectory(Path.GetDirectoryName(target));
                using(Stream input=entry.Open())using(FileStream output=new FileStream(target,FileMode.CreateNew,FileAccess.Write,FileShare.None)) {
                    byte[] buffer=new byte[131072];int count;while((count=input.Read(buffer,0,buffer.Length))>0){token.ThrowIfCancellationRequested();output.Write(buffer,0,count);}
                }
            }
        }
    }
    private static ProcessStartInfo StartInfo(string executable,string arguments,string toolsRoot) {
        ProcessStartInfo info=new ProcessStartInfo(executable,arguments){UseShellExecute=false,CreateNoWindow=true,RedirectStandardOutput=true,RedirectStandardError=true,WorkingDirectory=toolsRoot};
        AcademyToolEnvironment.Apply(info,toolsRoot,executable,null);info.EnvironmentVariables["PYTHONUTF8"]="1";
        string config=Inside(toolsRoot,"config");Directory.CreateDirectory(config);
        foreach(string name in new string[]{"JUPYTER_CONFIG_DIR","JUPYTER_DATA_DIR","JUPYTER_RUNTIME_DIR","MPLCONFIGDIR","IPYTHONDIR"}) {
            string folder=info.EnvironmentVariables[name];NoLinks(folder);Directory.CreateDirectory(folder);
        }
        string temporary=Inside(toolsRoot,@"cache\temp");Directory.CreateDirectory(temporary);info.EnvironmentVariables["TMP"]=temporary;info.EnvironmentVariables["TEMP"]=temporary;
        info.EnvironmentVariables["GIT_CONFIG_NOSYSTEM"]="1";info.EnvironmentVariables["GIT_CONFIG_GLOBAL"]=Inside(config,"gitconfig");
        return info;
    }
    private static void Run(string executable,string arguments,string toolsRoot,Action<string> progress,CancellationToken token) {
        using(OwnedJob job=new OwnedJob())using(Process process=new Process()) {
            process.StartInfo=StartInfo(executable,arguments,toolsRoot);
            process.OutputDataReceived+=delegate(object sender,DataReceivedEventArgs e){if(e.Data!=null)Log(progress,e.Data);};
            process.ErrorDataReceived+=delegate(object sender,DataReceivedEventArgs e){if(e.Data!=null)Log(progress,e.Data);};
            token.ThrowIfCancellationRequested();process.Start();
            try {job.Assign(process);}catch {try{process.Kill();}catch{}throw;}
            try {
                process.BeginOutputReadLine();process.BeginErrorReadLine();DateTime end=DateTime.UtcNow.AddHours(1);
                while(!process.WaitForExit(200)) {token.ThrowIfCancellationRequested();if(DateTime.UtcNow>end)throw new TimeoutException("The private tools process timed out. Retry to continue.");}
                process.WaitForExit();token.ThrowIfCancellationRequested();
                if(process.ExitCode!=0)throw new IOException("Private tool configuration failed (exit "+process.ExitCode+"). Review the setup log and retry.");
            } finally {job.Dispose();if(!process.HasExited)process.WaitForExit(10000);}
        }
    }
    private static string Quote(string value) { return LearningTools.Quote(value); }
    private static Dictionary<string,string> ScienceReceipt(string toolsRoot,string science,string receipt) {
        NoLinks(receipt);if(!File.Exists(receipt))return null;
        Dictionary<string,string> saved=Json.Deserialize<Dictionary<string,string>>(File.ReadAllText(receipt));
        if(saved==null||!saved.ContainsKey("product")||saved["product"]!=Product||!saved.ContainsKey("tools_root")||!Same(saved["tools_root"],toolsRoot)||!saved.ContainsKey("science")||!Same(saved["science"],science)||!saved.ContainsKey("phase"))
            throw new IOException("The scientific environment ownership receipt does not match its folder.");
        return saved;
    }
    private static bool NeedsScienceRepair(Dictionary<string,string> receipt,string requirementsHash) {
        return receipt!=null&&(receipt["phase"]!="verified"||!receipt.ContainsKey("requirements_sha256")||!Same(receipt["requirements_sha256"],requirementsHash));
    }
    private static string PipArguments(string cache,string requirements,bool repair) {
        return "-I -m pip --isolated --disable-pip-version-check --require-virtualenv install --no-user --no-input --no-warn-script-location --only-binary=:all: --require-hashes "+(repair?"--force-reinstall ":"")+"--index-url https://pypi.org/simple --cache-dir "+Quote(cache)+" -r "+Quote(requirements);
    }
    private static void RecoverScience(string toolsRoot,string science,Dictionary<string,string> previous,Action<string> progress) {
        if(!Directory.Exists(science))return;
        if(previous==null)throw new IOException("The science folder contains unrecognised files; use a new empty Academy tools folder.");
        if(previous["phase"]=="creating"||!File.Exists(Inside(science,@"Scripts\python.exe"))||!File.Exists(Path.Combine(science,"pyvenv.cfg"))) {
            string retired=Inside(toolsRoot,".retired");Directory.CreateDirectory(retired);NoLinks(science);
            Directory.Move(science,Inside(retired,"science-incomplete-"+Guid.NewGuid().ToString("N")));
            Log(progress,"Incomplete private environment retained for recovery; recreating it at its final path.");
        }
    }
    private static string InstallArchive(Archive item,string toolsRoot,Action<string> progress,CancellationToken token) {
        string folder=Inside(toolsRoot,item.folder),receipt=Path.Combine(folder,".academy-archive.json");
        string executable=Inside(folder,item.executable);
        if(Directory.Exists(folder)) {
            NoLinks(receipt);
            if(!File.Exists(receipt))throw new IOException("The tools package folder contains unrecognised files: "+folder);
            Dictionary<string,string> saved=Json.Deserialize<Dictionary<string,string>>(File.ReadAllText(receipt));
            if(saved.ContainsKey("sha256")&&Same(saved["sha256"],item.sha256)&&File.Exists(executable)){Log(progress,item.id+": private package already installed.");return executable;}
        }
        string cache=Inside(toolsRoot,"cache");Directory.CreateDirectory(cache);string archive=Download(item,cache,progress,token);
        string stagingRoot=Inside(toolsRoot,".staging");Directory.CreateDirectory(stagingRoot);
        string stage=Inside(stagingRoot,item.id+"-"+Guid.NewGuid().ToString("N"));Directory.CreateDirectory(stage);
        Log(progress,item.id+": configuring private files…");
        if(item.kind=="zip")Extract(archive,stage,token);
        else Run(archive,"/S /D="+stage,toolsRoot,progress,token);
        token.ThrowIfCancellationRequested();if(!File.Exists(Inside(stage,item.executable)))throw new IOException("The extracted "+item.id+" executable was not found. Existing tools were retained.");
        if(item.id=="vscode") {Directory.CreateDirectory(Inside(stage,"data"));Directory.CreateDirectory(Inside(stage,@"data\tmp"));}
        AtomicJson(Path.Combine(stage,".academy-archive.json"),new Dictionary<string,string>{{"sha256",item.sha256},{"id",item.id},{"version",item.version}});
        if(Directory.Exists(folder)) {
            string retired=Inside(toolsRoot,".retired");Directory.CreateDirectory(retired);
            Directory.Move(folder,Inside(retired,item.id+"-"+Guid.NewGuid().ToString("N")));
        }
        Directory.Move(stage,folder);return executable;
    }
    internal static string Install(string toolsRoot,Action<string> progress,CancellationToken token) {
        toolsRoot=NormalizeRoot(toolsRoot);Manifest manifest=Definitions();
        string requirements=Path.Combine(Root,"requirements-science.lock");if(!File.Exists(requirements))throw new FileNotFoundException("The scientific dependency lock is missing.",requirements);
        token.ThrowIfCancellationRequested();Directory.CreateDirectory(toolsRoot);
        string marker=Path.Combine(toolsRoot,Marker);if(!File.Exists(marker))AtomicJson(marker,new Dictionary<string,string>{{"product",Product},{"tools_root",toolsRoot}});
        NoLinks(Path.Combine(toolsRoot,".install.lock"));
        using(FileStream installationLock=new FileStream(Path.Combine(toolsRoot,".install.lock"),FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None)) {
            ServicePointManager.SecurityProtocol|=SecurityProtocolType.Tls12;
            Dictionary<string,string> paths=new Dictionary<string,string>{{"tools_root",toolsRoot}};string basePython=null;
            foreach(Archive item in manifest.archives) {
                token.ThrowIfCancellationRequested();string executable=InstallArchive(item,toolsRoot,progress,token);
                if(item.id=="python")basePython=executable;else paths[item.id]=executable;
            }
            if(basePython==null)throw new InvalidDataException("The private Python package is missing from the catalogue.");
            string science=Inside(toolsRoot,"science"),python=Inside(science,@"Scripts\python.exe"),scienceReceipt=Inside(toolsRoot,".science-install.json");
            string requirementsHash=Digest(requirements);Dictionary<string,string> previous=ScienceReceipt(toolsRoot,science,scienceReceipt);
            bool repair=NeedsScienceRepair(previous,requirementsHash);
            RecoverScience(toolsRoot,science,previous,progress);
            Dictionary<string,string> receipt=new Dictionary<string,string>{{"product",Product},{"tools_root",toolsRoot},{"science",science},{"phase","creating"},{"requirements_sha256",requirementsHash}};
            if(!File.Exists(python)){AtomicJson(scienceReceipt,receipt);Log(progress,"Creating the Academy-only scientific environment…");Run(basePython,"-I -m venv "+Quote(science),toolsRoot,progress,token);}
            NoLinks(Path.Combine(science,"pyvenv.cfg"));
            string config=File.ReadAllText(Path.Combine(science,"pyvenv.cfg"));
            if(config.IndexOf("include-system-site-packages = false",StringComparison.OrdinalIgnoreCase)<0)throw new IOException("The scientific environment is not isolated from system packages.");
            string baseCheck="import os,sys,site; assert not site.ENABLE_USER_SITE; assert os.path.normcase(os.path.realpath(sys.base_prefix)) == os.path.normcase(os.path.realpath("+Json.Serialize(Path.GetDirectoryName(basePython))+")); assert os.path.normcase(os.path.realpath(sys.prefix)) == os.path.normcase(os.path.realpath("+Json.Serialize(science)+")); print('Private Python ownership verified.')";
            Run(python,"-I -c "+Quote(baseCheck),toolsRoot,progress,token);
            string cache=Inside(toolsRoot,@"cache\pip");Directory.CreateDirectory(cache);
            receipt["phase"]="installing";AtomicJson(scienceReceipt,receipt);
            Log(progress,"Downloading and installing the pinned scientific packages into the private environment…");
            if(repair)Log(progress,"Repairing an interrupted or changed scientific installation from verified cached packages…");
            Run(python,PipArguments(cache,requirements,repair),toolsRoot,progress,token);
            Run(python,"-I -m pip --isolated --disable-pip-version-check check",toolsRoot,progress,token);
            string verification="import sys,site,notebook,ipykernel,ipykernel_launcher,pandas,numpy,matplotlib,sklearn,torch; assert not site.ENABLE_USER_SITE; assert sys.prefix != sys.base_prefix; assert int(pandas.DataFrame({'x':[1,2]}).x.sum())==3; assert int(numpy.array([1,2]).sum())==3; assert float(torch.tensor([1.,2.]).sum().item())==3.; print('Private scientific imports and CPU tensor check passed.')";
            Log(progress,"Verifying imports in the private Python environment…");Run(python,"-I -c "+Quote(verification),toolsRoot,progress,token);
            paths["python"]=python;ConfigureCode(paths,progress);token.ThrowIfCancellationRequested();receipt["phase"]="verified";AtomicJson(scienceReceipt,receipt);AtomicJson(Path.Combine(toolsRoot,"private-tools-state.json"),paths);
            Log(progress,"Private learning tools installed and verified. Existing system tools were not changed.");return python;
        }
    }

    private static string StripJsonComments(string value) {
        StringBuilder result=new StringBuilder();bool quoted=false,escaped=false;
        for(int i=0;i<value.Length;i++) {
            char c=value[i];
            if(quoted){result.Append(c);if(escaped)escaped=false;else if(c=='\\')escaped=true;else if(c=='"')quoted=false;continue;}
            if(c=='"'){quoted=true;result.Append(c);continue;}
            if(c=='/'&&i+1<value.Length&&value[i+1]=='/'){while(i<value.Length&&value[i]!='\n')i++;result.Append('\n');continue;}
            if(c=='/'&&i+1<value.Length&&value[i+1]=='*'){i+=2;while(i+1<value.Length&&!(value[i]=='*'&&value[i+1]=='/'))i++;i++;result.Append(' ');continue;}
            if(c==','){int next=i+1;while(next<value.Length&&Char.IsWhiteSpace(value[next]))next++;if(next<value.Length&&(value[next]=='}'||value[next]==']'))continue;}
            result.Append(c);
        }
        return result.ToString();
    }
    private static void ConfigureCode(Dictionary<string,string> paths,Action<string> progress) {
        string code;if(!paths.TryGetValue("vscode",out code)||String.IsNullOrEmpty(code))return;
        string folder=Path.GetDirectoryName(code),user=Inside(folder,@"data\user-data\User");Directory.CreateDirectory(user);
        string settings=Inside(user,"settings.json");Dictionary<string,object> values=new Dictionary<string,object>();
        if(File.Exists(settings)) {
            try{values=Json.Deserialize<Dictionary<string,object>>(StripJsonComments(File.ReadAllText(settings)))??values;}
            catch{Log(progress,"Existing Code settings could not be parsed and were preserved; select the private Python manually: "+paths["python"]);return;}
            string backup=settings+".before-academy";NoLinks(backup);if(!File.Exists(backup))File.Copy(settings,backup);
        }
        values["python.defaultInterpreterPath"]=paths["python"];
        string git;if(paths.TryGetValue("git",out git)&&!String.IsNullOrEmpty(git))values["git.path"]=git;
        object existing;Dictionary<string,object> terminal=values.TryGetValue("terminal.integrated.env.windows",out existing)?existing as Dictionary<string,object>:null;
        if(terminal==null)terminal=new Dictionary<string,object>();
        terminal["PATH"]=Path.GetDirectoryName(paths["python"])+";"+(String.IsNullOrEmpty(git)?"":Path.GetDirectoryName(git)+";")+"${env:PATH}";
        terminal["PYTHONNOUSERSITE"]="1";terminal["PIP_CONFIG_FILE"]="NUL";terminal["GIT_CONFIG_NOSYSTEM"]="1";
        terminal["GIT_CONFIG_GLOBAL"]=Inside(paths["tools_root"],@"config\gitconfig");
        values["terminal.integrated.env.windows"]=terminal;AtomicJson(settings,values);
        Log(progress,"Portable Code configured with the Academy Python, Git and private terminal settings.");
    }

    internal static int SelfTest(string report) {
        string home=Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),testRoot=Path.Combine(home,"MBANI-App-Tests");
        NoLinks(testRoot);Directory.CreateDirectory(testRoot);string area=Inside(testRoot,"managed-self-test-"+Guid.NewGuid().ToString("N"));Directory.CreateDirectory(area);
        List<string> checks=new List<string>();Action<bool,string> require=delegate(bool condition,string name){if(!condition)throw new Exception(name);checks.Add(name);};
        Action<Action,string> rejects=delegate(Action action,string name){bool rejected=false;try{action();}catch{rejected=true;}require(rejected,name);};
        rejects(delegate{NormalizeRoot(Path.GetPathRoot(home));},"Drive root rejected");
        rejects(delegate{NormalizeRoot(home);},"User home rejected");
        string unknown=Inside(area,"unrelated");Directory.CreateDirectory(unknown);File.WriteAllText(Path.Combine(unknown,"keep.txt"),"preserve");
        rejects(delegate{NormalizeRoot(unknown);},"Existing unrelated folder rejected without altering files");
        require(File.ReadAllText(Path.Combine(unknown,"keep.txt"))=="preserve","Unrelated file remains intact");
        string owned=Inside(area,"tools");Directory.CreateDirectory(owned);AtomicJson(Path.Combine(owned,Marker),new Dictionary<string,string>{{"product",Product},{"tools_root",owned}});
        require(Same(NormalizeRoot(owned),owned),"Owned tools root accepted");
        rejects(delegate{Inside(owned,@"..\escape.txt");},"Relative path escape rejected");
        rejects(delegate{Inside(owned,@"C:\escape.txt");},"Absolute package path rejected");
        rejects(delegate{Inside(owned,"file:stream");},"Alternate data stream path rejected");
        string badZip=Inside(area,"traversal.zip"),stage=Inside(area,"stage");Directory.CreateDirectory(stage);
        using(FileStream file=File.Create(badZip))using(ZipArchive zip=new ZipArchive(file,ZipArchiveMode.Create))using(StreamWriter writer=new StreamWriter(zip.CreateEntry("../escaped.txt").Open()))writer.Write("no");
        rejects(delegate{Extract(badZip,stage,CancellationToken.None);},"Traversal ZIP rejected");require(!File.Exists(Inside(area,"escaped.txt")),"Traversal ZIP did not write outside stage");
        string linkZip=Inside(area,"link.zip");using(FileStream file=File.Create(linkZip))using(ZipArchive zip=new ZipArchive(file,ZipArchiveMode.Create)){ZipArchiveEntry entry=zip.CreateEntry("link");entry.ExternalAttributes=unchecked((int)0xA1FF0000);}
        rejects(delegate{Extract(linkZip,stage,CancellationToken.None);},"Symlink ZIP entry rejected");
        string partial=Inside(area,"fixture.part");using(MemoryStream input=new MemoryStream(new byte[]{1,2}))CopyDownload(input,partial,0,4,null,CancellationToken.None,"fixture");
        using(MemoryStream input=new MemoryStream(new byte[]{3,4}))CopyDownload(input,partial,2,4,null,CancellationToken.None,"fixture");
        require(File.ReadAllBytes(partial).SequenceEqual(new byte[]{1,2,3,4}),"Partial download resumes without duplicating bytes");
        Archive fixture=new Archive{bytes=4,sha256=Digest(partial)};require(Verified(partial,fixture),"Exact archive length and hash accepted");
        File.WriteAllBytes(partial,new byte[]{4,3,2,1});require(!Verified(partial,fixture),"Corrupt cached download rejected by SHA-256");
        rejects(delegate{using(MemoryStream input=new MemoryStream(new byte[]{1,2,3,4,5}))CopyDownload(input,partial,0,4,null,CancellationToken.None,"fixture");},"Oversized stream rejected before installing any archive");
        string before=Environment.GetEnvironmentVariable("PATH");ProcessStartInfo info=StartInfo(Path.Combine(home,"fixture.exe"),"",owned);
        require(info.EnvironmentVariables["PYTHONNOUSERSITE"]=="1"&&info.EnvironmentVariables["PIP_CONFIG_FILE"]=="NUL"&&info.EnvironmentVariables["JUPYTER_CONFIG_DIR"].StartsWith(owned+"\\",StringComparison.OrdinalIgnoreCase),"Child environment isolates Python, pip and notebook configuration");
        require(Environment.GetEnvironmentVariable("PATH")==before,"Parent PATH remains unchanged");
        string state=Inside(owned,"private-tools-state.json");AtomicJson(state,new Dictionary<string,string>{{"tools_root",owned},{"python",Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.System),"cmd.exe")}});
        Dictionary<string,string> found=Paths(owned);require(found.ContainsKey("python")&&found.ContainsKey("vscode")&&found.ContainsKey("git")&&found.ContainsKey("spreadsheet")&&found["python"]==null,"Selection report cannot point outside the owned tools tree");
        Dictionary<string,object> jsonc=Json.Deserialize<Dictionary<string,object>>(StripJsonComments("{\"keep\":\"a,} http://example\", // comment\n\"value\": 2,}"));
        require(Convert.ToString(jsonc["keep"])=="a,} http://example"&&Convert.ToInt32(jsonc["value"])==2,"Code JSON comments and trailing commas do not corrupt string values");
        Dictionary<string,string> unfinished=new Dictionary<string,string>{{"phase","installing"},{"requirements_sha256","same"}};
        require(NeedsScienceRepair(unfinished,"same"),"Interrupted scientific package installation requires repair");
        string pipRepair=PipArguments(Inside(owned,"cache"),Inside(owned,"requirements.lock"),true);
        require(pipRepair.Contains("--force-reinstall")&&pipRepair.Contains("--require-hashes")&&pipRepair.Contains("--only-binary=:all:")&&pipRepair.Contains("--no-user"),"Repair reinstalls complete pinned wheels into the private environment");
        unfinished["phase"]="verified";require(!NeedsScienceRepair(unfinished,"same")&&NeedsScienceRepair(unfinished,"changed"),"Only a verified unchanged scientific lock avoids forced repair");
        string interrupted=Inside(owned,"science");Directory.CreateDirectory(interrupted);File.WriteAllText(Inside(interrupted,"preserve.txt"),"retained");
        rejects(delegate{RecoverScience(owned,interrupted,null,null);},"Unowned partial science folder remains untouched");
        unfinished["phase"]="creating";RecoverScience(owned,interrupted,unfinished,null);
        string retired=Inside(owned,".retired");string preserved=Directory.GetDirectories(retired).Single();
        require(!Directory.Exists(interrupted)&&File.ReadAllText(Inside(preserved,"preserve.txt"))=="retained","Interrupted owned venv is retained before recreation at its original final path");
        using(Process process=new Process()) {
            process.StartInfo=new ProcessStartInfo(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.System),@"WindowsPowerShell\v1.0\powershell.exe"),"-NoLogo -NoProfile -NonInteractive -Command Start-Sleep -Seconds 30"){UseShellExecute=false,CreateNoWindow=true};
            using(OwnedJob job=new OwnedJob()){process.Start();job.Assign(process);job.Dispose();require(process.WaitForExit(10000),"Closing owned process job terminates its child");}
        }
        AtomicJson(Path.GetFullPath(report),new {passed=true,checks=checks,area=area,network_downloads=false,global_installs=false});return 0;
    }

    // A job owns the whole child process tree. Closing it on cancellation or
    // failure kills descendants (including pip/download subprocesses) as well.
    private sealed class OwnedJob : IDisposable {
        private IntPtr handle;
        [StructLayout(LayoutKind.Sequential)]private struct Basic {public long PerProcessUserTimeLimit,PerJobUserTimeLimit;public uint LimitFlags;public UIntPtr MinimumWorkingSetSize,MaximumWorkingSetSize;public uint ActiveProcessLimit;public UIntPtr Affinity;public uint PriorityClass,SchedulingClass;}
        [StructLayout(LayoutKind.Sequential)]private struct Io {public ulong ReadOperationCount,WriteOperationCount,OtherOperationCount,ReadTransferCount,WriteTransferCount,OtherTransferCount;}
        [StructLayout(LayoutKind.Sequential)]private struct Extended {public Basic BasicLimitInformation;public Io IoInfo;public UIntPtr ProcessMemoryLimit,JobMemoryLimit,PeakProcessMemoryUsed,PeakJobMemoryUsed;}
        [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true)]private static extern IntPtr CreateJobObject(IntPtr security,string name);
        [DllImport("kernel32.dll",SetLastError=true)]private static extern bool SetInformationJobObject(IntPtr job,int information,IntPtr value,uint length);
        [DllImport("kernel32.dll",SetLastError=true)]private static extern bool AssignProcessToJobObject(IntPtr job,IntPtr process);
        [DllImport("kernel32.dll")]private static extern bool CloseHandle(IntPtr value);
        internal OwnedJob() {
            handle=CreateJobObject(IntPtr.Zero,null);if(handle==IntPtr.Zero)throw new IOException("Could not create the private setup process job.");
            Extended limits=new Extended();limits.BasicLimitInformation.LimitFlags=0x2000;int size=Marshal.SizeOf(limits);IntPtr value=Marshal.AllocHGlobal(size);
            try{Marshal.StructureToPtr(limits,value,false);if(!SetInformationJobObject(handle,9,value,(uint)size))throw new IOException("Could not isolate the setup process tree.");}catch{Dispose();throw;}finally{Marshal.FreeHGlobal(value);}
        }
        internal void Assign(Process process) {if(!AssignProcessToJobObject(handle,process.Handle))throw new IOException("Could not own the private setup process tree.");}
        public void Dispose(){if(handle!=IntPtr.Zero){CloseHandle(handle);handle=IntPtr.Zero;}}
    }
}
