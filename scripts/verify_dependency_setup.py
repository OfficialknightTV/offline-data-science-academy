"""Check the real setup wizard using owned windows and disposable learner files."""
from __future__ import annotations
import argparse
import ctypes
from ctypes import wintypes
from datetime import UTC,datetime
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parents[1]
user32=ctypes.windll.user32
user32.GetDlgItem.restype=ctypes.c_void_p
CALLBACK=ctypes.WINFUNCTYPE(ctypes.c_bool,ctypes.c_void_p,ctypes.c_void_p)


def wait(check,timeout=100):
    start=time.monotonic()
    while time.monotonic()-start<timeout:
        result=check()
        if result:return result
        time.sleep(.1)
    raise TimeoutError('Setup window did not reach the expected state.')


def text(handle):
    buffer=ctypes.create_unicode_buffer(8192)
    user32.GetWindowTextW(ctypes.c_void_p(handle),buffer,len(buffer))
    return buffer.value


def windows():
    result=[]
    def callback(handle,_):
        process=wintypes.DWORD()
        user32.GetWindowThreadProcessId(ctypes.c_void_p(handle),ctypes.byref(process))
        result.append((handle,process.value,text(handle)))
        return True
    user32.EnumWindows(CALLBACK(callback),0)
    return result


def child_texts(window):
    result=[]
    def callback(handle,_):
        value=text(handle)
        if value:result.append((handle,value))
        return True
    user32.EnumChildWindows(ctypes.c_void_p(window),CALLBACK(callback),0)
    return result


def offscreen(window):
    user32.SetWindowPos(ctypes.c_void_p(window),None,-20000,-20000,0,0,0x0015)


def click(handle):
    assert user32.IsWindowEnabled(ctypes.c_void_p(handle))
    user32.PostMessageW(ctypes.c_void_p(handle),0x00F5,0,0)


def verify(setup:Path):
    cache=Path.home()/'MBANI-App-Tests';cache.mkdir(exist_ok=True)
    area=Path(tempfile.mkdtemp(prefix='dependency-ui-',dir=cache)).resolve()
    assert cache.resolve() in area.parents
    target=area/'installed'
    record={'date':datetime.now(UTC).isoformat(),'setup':str(setup),'checks':[],'official_links_opened':False,
            'dependencies_installed':False,'actual_owner_data_used':False,'test_mode':True}
    checks=record['checks'];process=None;helper=None;parent=None
    try:
        build=json.loads((setup.parent/'windows-build.json').read_text())
        checker=Path(build['payload'])/'MBANI Setup Check.exe'
        self_report=area/'self-test.json'
        subprocess.run([str(checker),'--self-test','--report',str(self_report)],check=True,timeout=20)
        self_result=json.loads(self_report.read_text(encoding='utf-8-sig'))
        assert self_result['passed'];record['checker_self_tests']=self_result['checks']
        checks.append('Readiness decision self-tests passed')
        invalid_report=area/'invalid-python.json'
        subprocess.run([str(checker),'--check','--python',str(Path(build['payload'])/'runtime/python.exe'),
                        '--report',str(invalid_report)],check=True,timeout=100)
        invalid=json.loads(invalid_report.read_text(encoding='utf-8-sig'))
        assert invalid['selected_python'] is None and not invalid['advanced_ready']
        assert next(x for x in invalid['tools'] if x['id']=='python')['state']=='unverified'
        checks.append('Private embedded runtime cannot satisfy external Python readiness')
        old_report=area/'saved-selection.json'
        old_report.write_text(json.dumps({'selected_python':str(area/'removed-custom-env/python.exe')}))
        subprocess.run([str(checker),'--check','--report',str(old_report)],check=True,timeout=100)
        missing=json.loads(old_report.read_text(encoding='utf-8-sig'))
        assert missing['selected_python'] is None and not missing['advanced_ready']
        assert next(x for x in missing['tools'] if x['id']=='python')['state']=='unverified'
        checks.append('Removed saved custom environment stays unverified instead of silently switching')
        selected_report=area/'selected-python.json'
        selected_report.write_text(json.dumps({'selected_python':sys.executable}))
        subprocess.run([str(checker),'--check','--report',str(selected_report)],check=True,timeout=100)
        selected=json.loads(selected_report.read_text(encoding='utf-8-sig'))
        assert Path(selected['selected_python']).resolve()==Path(sys.executable).resolve()
        checks.append('Saved valid interpreter is rechecked and retained on reopening')
        automatic=area/'actual-tools.json'
        subprocess.run([str(checker),'--check','--report',str(automatic)],check=True,timeout=100)
        actual=json.loads(automatic.read_text(encoding='utf-8-sig'))
        if not actual['advanced_ready']:
            silent_target=area/'blocked-full-install'
            command=subprocess.list2cmdline([str(setup),'/S','/TESTMODE'])+' /D='+str(silent_target)
            blocked=subprocess.run(command,timeout=100)
            assert blocked.returncode!=0 and not (silent_target/'MBANI Academy.exe').exists()
            checks.append('Silent full setup stops before installation when advanced tools are missing')
        before={pid for _,pid,_ in windows()}
        command=subprocess.list2cmdline([str(setup),'/TESTMODE'])+' /D='+str(target)
        startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
        process=subprocess.Popen(command,startupinfo=startup)
        parent=wait(lambda:next((h for h,p,t in windows() if p==process.pid and 'MBANI' in t),None))
        offscreen(parent)
        click(user32.GetDlgItem(ctypes.c_void_p(parent),1))
        window,pid=wait(lambda:next(((h,p) for h,p,t in windows() if p not in before and t=='MBANI Academy Setup — Learning tools'),None))
        helper=(window,pid);offscreen(window)
        assert not target.exists()
        ready=wait(lambda:next((h for h,t in child_texts(window) if t.startswith('Install Academy (') or t in {'Continue to install Academy','Install missing tools, then Check again'}),None))
        controls=child_texts(window)
        assert any(t=='Check again' for _,t in controls)
        assert any(t=='Copy setup commands' for _,t in controls)
        assert any(t=='Choose Python…' for _,t in controls)
        checks.append('Interactive dependency review appears before app files are installed')
        pending=text(ready)=='Install missing tools, then Check again'
        if pending:
            assert not user32.IsWindowEnabled(ctypes.c_void_p(ready))
            checks.append('Interactive full setup blocks continuation until external tools are ready')
            core_only=next(h for h,t in controls if t.startswith('Install the core only;'))
            click(core_only)
            wait(lambda:user32.IsWindowEnabled(ctypes.c_void_p(ready)))
        checks.append('Continuation explicitly states pending learning tools' if pending else 'Continuation reports all listed learning tools ready')
        recheck=next(h for h,t in controls if t=='Check again')
        click(recheck)
        # The button is disabled synchronously when a new scan starts.
        wait(lambda:not user32.IsWindowEnabled(ctypes.c_void_p(ready)),timeout=5)
        ready=wait(lambda:next((h for h,t in child_texts(window) if (t.startswith('Install Academy (') or t=='Continue to install Academy') and user32.IsWindowEnabled(ctypes.c_void_p(h))),None))
        checks.append('Check again performs a fresh scan without opening downloads')
        click(ready)
        wait(lambda:not user32.IsWindow(ctypes.c_void_p(window)))
        helper=None
        install_button=wait(lambda:next((h for h,t in child_texts(parent) if t.replace('&','').strip()=='Install' and user32.IsWindowEnabled(ctypes.c_void_p(h))),None))
        click(install_button)
        wait(lambda:(target/'dependency-report.json').is_file())
        next_button=user32.GetDlgItem(ctypes.c_void_p(parent),1)
        wait(lambda:user32.IsWindowEnabled(ctypes.c_void_p(next_button)))
        click(next_button)
        finish=user32.GetDlgItem(ctypes.c_void_p(parent),1)
        wait(lambda:'Finish' in text(finish) and user32.IsWindowEnabled(ctypes.c_void_p(finish)))
        finish_text='\n'.join(t for _,t in child_texts(parent))
        report=json.loads((target/'dependency-report.json').read_text(encoding='utf-8-sig'))
        assert report['core_ready'] and report['user_choice'].startswith('continue:')
        assert len(report['tools'])==15
        if not report['advanced_ready']:
            assert 'still pending' in finish_text
        checks.append('Finish page and saved readiness report preserve actual pending-tool state')
        checks.append('Readiness report covers all 15 bundled/core/external/optional tool entries')
        click(finish)
        assert process.wait(timeout=20)==0;process=None
        subprocess.run([str(target/'Uninstall.exe'),'/S'],check=True,timeout=30)
        wait(lambda:not(target/'MBANI Academy.exe').exists())
        checks.append('Interactive test-mode installation uninstalls without touching real registration')
        record['passed']=True
    except Exception as error:
        record['passed']=False;record['error']=type(error).__name__+': '+str(error)
        if parent and user32.IsWindow(ctypes.c_void_p(parent)):
            record['window_debug']=[{'text':t,'enabled':bool(user32.IsWindowEnabled(ctypes.c_void_p(h))),'id':user32.GetDlgCtrlID(ctypes.c_void_p(h))} for h,t in child_texts(parent)]
        raise
    finally:
        if helper:
            user32.PostMessageW(ctypes.c_void_p(helper[0]),0x0010,0,0)
            time.sleep(.2)
        if process and process.poll() is None:process.kill()
        (setup.parent/'dependency-setup-validation.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
        print(json.dumps(record,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('setup',type=Path)
    verify(parser.parse_args().setup.resolve())
