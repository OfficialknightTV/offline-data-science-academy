using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Threading;

internal static class ToolSelection {
    internal static bool Private(string path) {return !String.IsNullOrEmpty(path)&&Path.GetFullPath(path).StartsWith(LearningTools.ManagedRoot.TrimEnd('\\')+"\\",StringComparison.OrdinalIgnoreCase);}
    internal static SetupReport Check(List<ToolDefinition> definitions,string preferred) {
        SetupReport report=new SetupReport {checked_at_utc=DateTime.UtcNow.ToString("o"),tools_root=LearningTools.ManagedRoot};
        ToolInventory inventory=ToolDiscovery.Scan(preferred,LearningTools.ManagedRoot,LearningTools.ExtraSearchRoots,LearningTools.ProbeToken,message=>LearningTools.ScanProgress(message));
        LearningTools.LastInventory=inventory;
        LearningTools.LastCandidates=inventory.Python.Where(p=>!LearningTools.ExcludedPython(p)).Take(32).ToList();
        Dictionary<string,string> owned=ManagedTools.Paths(LearningTools.ManagedRoot);
        string privatePython=owned["python"];
        if(!String.IsNullOrEmpty(privatePython)&&!LearningTools.ExcludedPython(privatePython)&&!LearningTools.LastCandidates.Contains(privatePython))LearningTools.LastCandidates.Insert(0,privatePython);
        bool invalidPreferred=!String.IsNullOrEmpty(preferred)&&LearningTools.ExcludedPython(preferred);
        string selected=null;Dictionary<string,object> probe=new Dictionary<string,object>();
        if(invalidPreferred)probe["error"]="The saved interpreter is unavailable. Choose another detected Python or locate it in Tool locations.";
        else if(!String.IsNullOrEmpty(preferred)) {selected=preferred;LearningTools.ScanProgress("Checking "+selected);probe=LearningTools.Probe(selected,false);}
        else {
            List<KeyValuePair<string,int>> ranked=new List<KeyValuePair<string,int>>();
            foreach(string path in LearningTools.LastCandidates) {
                LearningTools.ProbeToken.ThrowIfCancellationRequested();
                LearningTools.ScanProgress("Checking Python: "+path);
                Dictionary<string,object> light=LearningTools.Probe(path,true);
                if(LearningTools.FullPython(light))ranked.Add(new KeyValuePair<string,int>(path,LearningTools.Child(light,"modules").Values.Count(x=>LearningTools.Text(LearningTools.Object(x),"state")=="present")));
            }
            int best=-1;
            foreach(KeyValuePair<string,int> candidate in ranked.OrderByDescending(x=>x.Value).Take(4)) {
                LearningTools.ProbeToken.ThrowIfCancellationRequested();
                LearningTools.ScanProgress("Verifying packages: "+candidate.Key);
                Dictionary<string,object> tested=LearningTools.Probe(candidate.Key,false);
                int score=LearningTools.FullPython(tested)?LearningTools.Child(tested,"modules").Values.Count(x=>LearningTools.Text(LearningTools.Object(x),"state")=="ready"):-1;
                if(score>best){best=score;selected=candidate.Key;probe=tested;}
                if(score>=11)break;
            }
        }
        report.selected_python=selected;
        report.python_user_site=!Private(selected)&&probe.ContainsKey("user_site")&&Convert.ToBoolean(probe["user_site"]);
        report.python_selection=selected==null?"not-selected":Private(selected)?"private":"detected";
        report.can_create_venv=LearningTools.ModuleState(probe,"ensurepip")=="ready";
        report.selected_tools=new Dictionary<string,string>();
        if(!String.IsNullOrEmpty(selected))report.selected_tools["python"]=selected;
        foreach(string id in new string[]{"vscode","git","spreadsheet"}) {
            string chosen=null;
            string preference; if(LearningTools.PreferredTools.TryGetValue(id,out preference)&&File.Exists(preference))chosen=preference;
            if(chosen==null&&owned.ContainsKey(id)&&File.Exists(owned[id]))chosen=owned[id];
            if(chosen==null&&inventory.Applications.ContainsKey(id))chosen=inventory.Applications[id].FirstOrDefault(File.Exists);
            if(chosen!=null)report.selected_tools[id]=chosen;
        }
        foreach(ToolDefinition definition in definitions) {
            ToolResult result=new ToolResult{id=definition.id,title=definition.title,purpose=definition.purpose,url=definition.url,advanced=definition.advanced,state="missing",detail="Not found. Choose a location, scan another folder, or prepare missing tools."};
            string path=null;
            if(definition.kind=="windows") {if(LearningTools.SupportedWindows()){result.state="ready";result.detail="Supported 64-bit Windows detected.";}}
            else if(definition.kind=="bundled") {result.state="bundled";result.detail="Included with the Academy.";}
            else if(definition.kind=="framework") {if(LearningTools.FrameworkRelease()>=528040){result.state="ready";result.detail=".NET Framework 4.8 or newer detected.";}}
            else if(definition.kind=="browser")path=LearningTools.Browser();
            else if(definition.kind=="python") {
                if(LearningTools.FullPython(probe)){result.state="ready";path=selected;}
                else if(probe.ContainsKey("error")){result.state="unverified";result.detail=LearningTools.Text(probe,"error");}
            } else if(definition.kind=="module") {
                if(LearningTools.FullPython(probe)) {
                    Dictionary<string,object> module=LearningTools.Child(LearningTools.Child(probe,"modules"),definition.module);
                    result.state=LearningTools.Text(module,"state");if(result.state=="")result.state="unverified";
                    result.detail=LearningTools.Text(module,"version");if(result.detail=="")result.detail=LearningTools.Text(module,"detail");
                    if(definition.id=="notebook"&&result.state=="ready"&&(LearningTools.ModuleState(probe,"ipykernel")!="ready"||LearningTools.ModuleState(probe,"ipykernel_launcher")!="ready")){result.state="missing";result.detail="Notebook's kernel or launcher is missing in this Python.";}
                    if(result.state=="ready")result.detail+=" · "+selected;
                } else {result.state="unverified";result.detail="Choose a working Python environment to check its packages.";}
            } else if(report.selected_tools.ContainsKey(definition.id)) {
                path=report.selected_tools[definition.id];
                if(definition.id=="git"&&LearningTools.Run(path,"--version",5).code!=0){result.state="broken";result.detail="Git was found but its version check failed.";path=null;report.selected_tools.Remove("git");}
            } else if(definition.id=="powerbi") {path=LearningTools.FirstFile(LearningTools.AppPath("PBIDesktop.exe"),Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),@"Microsoft Power BI Desktop\bin\PBIDesktop.exe"));if(path==null){result.state="optional";result.detail="Optional. A spreadsheet route is supplied.";}}
            if(path!=null){result.state="ready";result.path=path;result.origin=Private(path)?"Academy private":"Detected existing";result.detail=result.origin+": "+path;}
            report.tools.Add(result);
        }
        report.core_ready=report.tools.Where(x=>new string[]{"windows","framework","browser"}.Contains(x.id)).All(x=>x.state=="ready");
        report.science_ready=report.tools.Where(x=>new string[]{"python","notebook","pandas","numpy","matplotlib","sklearn","torch"}.Contains(x.id)).All(x=>x.state=="ready");
        report.advanced_ready=report.tools.Where(x=>x.advanced).All(x=>x.state=="ready");
        report.scan_directories=inventory.DirectoriesChecked;report.scan_limited=inventory.Truncated;
        LearningTools.ActiveTools=new Dictionary<string,string>(report.selected_tools);
        return report;
    }
}
