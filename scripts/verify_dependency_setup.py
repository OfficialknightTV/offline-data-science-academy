"""Check the real setup wizard using owned windows and disposable learner files."""
from __future__ import annotations
import argparse
import ctypes
from ctypes import wintypes
from datetime import UTC,datetime,timedelta
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import time
import zlib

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


def welcome_brand_bounds(window):
    title=next(h for h,t in child_texts(window) if t=='Install MBANI Academy')
    title_rect=wintypes.RECT()
    assert user32.GetWindowRect(ctypes.c_void_p(title),ctypes.byref(title_rect))
    images=[]
    def callback(handle,_):
        # SS_BITMAP is the native image control used by NSIS Welcome.
        if user32.IsWindowVisible(ctypes.c_void_p(handle)) and user32.GetWindowLongW(ctypes.c_void_p(handle),-16)&0x1f==14:
            rectangle=wintypes.RECT()
            user32.GetWindowRect(ctypes.c_void_p(handle),ctypes.byref(rectangle))
            if rectangle.bottom-rectangle.top>200:images.append(rectangle)
        return True
    user32.EnumChildWindows(ctypes.c_void_p(window),CALLBACK(callback),0)
    assert images,'The visible welcome artwork control was not found.'
    assert all(image.right<=title_rect.left for image in images),'Welcome artwork overlaps the title text.'
    return {'sidebar_width':images[0].right-images[0].left,'sidebar_height':images[0].bottom-images[0].top,
            'title_gap_pixels':title_rect.left-images[0].right,'artwork_overlaps_title':False}


def directory_brand_bounds(window):
    image=user32.GetDlgItem(ctypes.c_void_p(window),1046)
    title=user32.GetDlgItem(ctypes.c_void_p(window),1037)
    assert image and title and user32.IsWindowVisible(ctypes.c_void_p(image))
    image_rect=wintypes.RECT();title_rect=wintypes.RECT();window_rect=wintypes.RECT()
    user32.GetWindowRect(ctypes.c_void_p(image),ctypes.byref(image_rect))
    user32.GetWindowRect(ctypes.c_void_p(title),ctypes.byref(title_rect))
    user32.GetWindowRect(ctypes.c_void_p(window),ctypes.byref(window_rect))
    assert image_rect.left>=title_rect.right,'Header artwork overlaps the title control.'
    assert image_rect.right<=window_rect.right,'Header artwork is clipped at the window edge.'
    return {'header_width':image_rect.right-image_rect.left,'header_height':image_rect.bottom-image_rect.top,
            'title_gap_pixels':image_rect.left-title_rect.right,'right_margin_pixels':window_rect.right-image_rect.right,
            'artwork_overlaps_title':False,'artwork_clipped':False}


def capture_owned_window(window, expected_pid, destination):
    """Render only the owned window via PrintWindow, including when offscreen."""
    process=wintypes.DWORD()
    user32.GetWindowThreadProcessId(ctypes.c_void_p(window),ctypes.byref(process))
    assert process.value==expected_pid,'Screenshot target is not the owned test process.'
    gdi=ctypes.windll.gdi32
    user32.GetWindowDC.argtypes=[ctypes.c_void_p];user32.GetWindowDC.restype=ctypes.c_void_p
    user32.ReleaseDC.argtypes=[ctypes.c_void_p,ctypes.c_void_p]
    gdi.CreateCompatibleDC.argtypes=[ctypes.c_void_p];gdi.CreateCompatibleDC.restype=ctypes.c_void_p
    gdi.CreateCompatibleBitmap.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int];gdi.CreateCompatibleBitmap.restype=ctypes.c_void_p
    gdi.SelectObject.argtypes=[ctypes.c_void_p,ctypes.c_void_p];gdi.SelectObject.restype=ctypes.c_void_p
    gdi.DeleteObject.argtypes=[ctypes.c_void_p];gdi.DeleteDC.argtypes=[ctypes.c_void_p]
    user32.PrintWindow.argtypes=[ctypes.c_void_p,ctypes.c_void_p,wintypes.UINT]
    gdi.GetDIBits.argtypes=[ctypes.c_void_p,ctypes.c_void_p,wintypes.UINT,wintypes.UINT,ctypes.c_void_p,ctypes.c_void_p,wintypes.UINT]
    rectangle=wintypes.RECT()
    assert user32.GetWindowRect(ctypes.c_void_p(window),ctypes.byref(rectangle))
    width,height=rectangle.right-rectangle.left,rectangle.bottom-rectangle.top
    assert 100<=width<=4000 and 100<=height<=4000
    # Show without activation while kept offscreen, then paint its own child
    # controls. No desktop/screen pixels or other windows are read.
    user32.ShowWindow(ctypes.c_void_p(window),4)
    user32.RedrawWindow(ctypes.c_void_p(window),None,None,0x185)
    source=user32.GetWindowDC(ctypes.c_void_p(window))
    memory=gdi.CreateCompatibleDC(source);bitmap=gdi.CreateCompatibleBitmap(source,width,height)
    assert source and memory and bitmap
    old=gdi.SelectObject(memory,bitmap)
    try:
        assert user32.PrintWindow(ctypes.c_void_p(window),memory,2),'Owned-window rendering failed.'
        gdi.SelectObject(memory,old);old=None
        header=struct.pack('<IiiHHIIiiII',40,width,-height,1,32,0,width*height*4,0,0,0,0)
        info=ctypes.create_string_buffer(header+bytes(1024))
        pixels=ctypes.create_string_buffer(width*height*4)
        assert gdi.GetDIBits(source,bitmap,0,height,pixels,info,0)==height
        bgra=pixels.raw;rgb=bytearray(width*height*3)
        rgb[0::3]=bgra[2::4];rgb[1::3]=bgra[1::4];rgb[2::3]=bgra[0::4]
        def chunk(kind,data):
            return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
        rows=b''.join(b'\0'+rgb[start:start+width*3] for start in range(0,len(rgb),width*3))
        png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(rows,6))+chunk(b'IEND',b'')
        destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(png)
        return {'file':str(destination.relative_to(ROOT)),'width':width,'height':height,'method':'PrintWindow: owned process only'}
    finally:
        if old:gdi.SelectObject(memory,old)
        gdi.DeleteObject(bitmap);gdi.DeleteDC(memory);user32.ReleaseDC(ctypes.c_void_p(window),source)


def verify(setup:Path):
    cache=Path.home()/'MBANI-App-Tests';cache.mkdir(exist_ok=True)
    area=Path(tempfile.mkdtemp(prefix='dependency-ui-',dir=cache)).resolve()
    assert cache.resolve() in area.parents
    target=area/'installed'
    record={'date':datetime.now(UTC).isoformat(),'setup':str(setup),'area':str(area),'checks':[],'official_links_opened':False,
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
        old_report.write_text(json.dumps({'selected_python':str(area/'removed-custom-env/python.exe'),'tools_root':str(Path(build['payload'])/'Tools'),'python_selection':'external-explicit'}))
        subprocess.run([str(checker),'--check','--report',str(old_report)],check=True,timeout=100)
        missing=json.loads(old_report.read_text(encoding='utf-8-sig'))
        assert missing['selected_python'] is None and not missing['advanced_ready']
        assert next(x for x in missing['tools'] if x['id']=='python')['state']=='unverified'
        checks.append('Removed saved custom environment stays unverified instead of silently switching')
        selected_report=area/'selected-python.json'
        selected_report.write_text(json.dumps({'selected_python':sys.executable,'tools_root':str(Path(build['payload'])/'Tools'),'python_selection':'external-explicit'}))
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
        wait(lambda:any('Install MBANI Academy' in t for _,t in child_texts(parent)))
        # A hidden startup window is shown only offscreen, without activation,
        # before checking actual native image/text control bounds.
        user32.ShowWindow(ctypes.c_void_p(parent),4)
        record['welcome_brand_bounds']=welcome_brand_bounds(parent)
        record['screenshots']=[capture_owned_window(parent,process.pid,ROOT/'docs/previews/windows-setup-2.3.0.png')]
        click(user32.GetDlgItem(ctypes.c_void_p(parent),1))
        # Folder selection now precedes downloading so private tools are placed
        # in the actual chosen installation's Tools folder.
        directory_next=wait(lambda:next((h for h,t in child_texts(parent) if 'Browse' in t.replace('&','')),None))
        record['directory_brand_bounds']=directory_brand_bounds(parent)
        record['screenshots'].append(capture_owned_window(parent,process.pid,ROOT/'docs/previews/windows-directory-2.3.0.png'))
        click(user32.GetDlgItem(ctypes.c_void_p(parent),1))
        window,pid=wait(lambda:next(((h,p) for h,p,t in windows() if p not in before and t=='MBANI Academy Setup — Learning tools'),None))
        helper=(window,pid);offscreen(window)
        assert not target.exists()
        ready=wait(lambda:next((h for h,t in child_texts(window) if t.startswith('Install Academy (') or t in {'Continue to install Academy','Install missing tools, then Check again'}),None))
        controls=child_texts(window)
        assert any(t=='Check again' for _,t in controls)
        assert any(t=='Download private tools' for _,t in controls)
        assert any(t=='Choose Python…' for _,t in controls)
        assert any('ACADEMY' in t and 'WINDOWS SETUP' in t for _,t in controls)
        record['screenshots'].append(capture_owned_window(window,pid,ROOT/'docs/previews/windows-tools-2.3.0.png'))
        checks.append('MBANI wordmark header and private download action appear in actual setup windows')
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
        # .NET Framework UtcNow can have a coarser clock than Python's precise
        # Windows clock. Separate scans, then allow one small timer tick.
        time.sleep(.12)
        rechecked_after=datetime.now(UTC)
        record['recheck_requested_at_utc']=rechecked_after.isoformat()
        click(recheck)
        # With an empty private folder the scan may finish between polls. Its
        # saved checked_at timestamp below proves that the recheck ran afresh.
        time.sleep(.2)
        ready=wait(lambda:next((h for h,t in child_texts(window) if (t.startswith('Install Academy (') or t=='Continue to install Academy') and user32.IsWindowEnabled(ctypes.c_void_p(h))),None))
        checks.append('Check again performs a fresh scan without opening downloads')
        click(ready)
        wait(lambda:not user32.IsWindow(ctypes.c_void_p(window)))
        helper=None
        # Approving the dependency review starts the install-files page.
        wait(lambda:(target/'dependency-report.json').is_file())
        next_button=user32.GetDlgItem(ctypes.c_void_p(parent),1)
        wait(lambda:user32.IsWindowEnabled(ctypes.c_void_p(next_button)))
        if 'Finish' not in text(next_button):
            click(next_button)
        finish=user32.GetDlgItem(ctypes.c_void_p(parent),1)
        wait(lambda:'Finish' in text(finish) and user32.IsWindowEnabled(ctypes.c_void_p(finish)))
        wait(lambda:any(t.startswith('Academy installed.') for _,t in child_texts(parent)))
        finish_text='\n'.join(t for _,t in child_texts(parent))
        report=json.loads((target/'dependency-report.json').read_text(encoding='utf-8-sig'))
        assert report['core_ready'] and report['user_choice'].startswith('continue:')
        record['report_checked_at_utc']=report['checked_at_utc']
        assert datetime.fromisoformat(report['checked_at_utc'].replace('Z','+00:00'))>=rechecked_after-timedelta(milliseconds=50)
        assert len(report['tools'])==15
        assert Path(report['tools_root']).resolve()==(target/'Tools').resolve()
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
