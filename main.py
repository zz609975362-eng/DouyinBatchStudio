import sys, re, shutil, subprocess, threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QTextEdit,QLineEdit,QFileDialog,QSpinBox,QTableWidget,QTableWidgetItem,QHeaderView,QMessageBox)
import yt_dlp

URL_RE = re.compile(r'https?://[^\s，,]+')
class Signals(QObject):
    update = Signal(int,str,str)
    log = Signal(str)
    done = Signal()

class Window(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle('抖音批量下载与画幅转换'); self.resize(980,680)
        self.sig=Signals(); self.sig.update.connect(self.update_row); self.sig.log.connect(self.log); self.sig.done.connect(self.finished)
        self.stop=threading.Event(); self.running=False
        root=QWidget(); lay=QVBoxLayout(root)
        h=QLabel('抖音批量下载与画幅转换'); h.setStyleSheet('font-size:24px;font-weight:700'); lay.addWidget(h)
        lay.addWidget(QLabel('粘贴抖音分享文案或链接，支持多条链接（每条一行或直接粘贴分享文案）。'))
        self.links=QTextEdit(); self.links.setPlaceholderText('粘贴抖音分享链接……'); self.links.setMinimumHeight(120); lay.addWidget(self.links)
        row=QHBoxLayout(); self.folder=QLineEdit(str(Path.home()/'Videos'/'DouyinBatch')); b=QPushButton('选择目录'); b.clicked.connect(self.pick); row.addWidget(QLabel('保存到')); row.addWidget(self.folder,1); row.addWidget(b); lay.addLayout(row)
        row=QHBoxLayout(); row.addWidget(QLabel('并发数')); self.workers=QSpinBox(); self.workers.setRange(1,8); self.workers.setValue(3); row.addWidget(self.workers); row.addStretch(); self.start=QPushButton('开始处理'); self.start.clicked.connect(self.begin); self.stopbtn=QPushButton('停止'); self.stopbtn.clicked.connect(self.cancel); self.stopbtn.setEnabled(False); row.addWidget(self.start); row.addWidget(self.stopbtn); lay.addLayout(row)
        self.table=QTableWidget(0,4); self.table.setHorizontalHeaderLabels(['序号','链接','状态','结果']); self.table.horizontalHeader().setSectionResizeMode(1,QHeaderView.Stretch); self.table.horizontalHeader().setSectionResizeMode(3,QHeaderView.Stretch); lay.addWidget(self.table,1)
        lay.addWidget(QLabel('日志')); self.logs=QTextEdit(); self.logs.setReadOnly(True); self.logs.setMaximumHeight(110); lay.addWidget(self.logs)
        note=QLabel('说明：只能处理你有权下载的公开内容；是否能取得无水印源文件取决于抖音实际提供的资源。不会绕过登录、付费或访问权限。'); note.setWordWrap(True); lay.addWidget(note)
        self.setCentralWidget(root)
    def pick(self):
        p=QFileDialog.getExistingDirectory(self,'选择保存目录',self.folder.text())
        if p:self.folder.setText(p)
    def begin(self):
        urls=list(dict.fromkeys(u.rstrip('。；;，,）)]}') for u in URL_RE.findall(self.links.toPlainText())))
        if not urls: QMessageBox.warning(self,'提示','没有识别到链接'); return
        out=Path(self.folder.text().strip())
        if not str(out): QMessageBox.warning(self,'提示','请选择保存目录'); return
        out.mkdir(parents=True,exist_ok=True); self.stop.clear(); self.running=True
        self.table.setRowCount(len(urls))
        for i,u in enumerate(urls):
            for c,v in enumerate([str(i+1),u,'等待中','']): self.table.setItem(i,c,QTableWidgetItem(v))
        self.start.setEnabled(False); self.stopbtn.setEnabled(True)
        threading.Thread(target=self.batch,args=(urls,out,self.workers.value()),daemon=True).start()
    def batch(self,urls,out,n):
        with ThreadPoolExecutor(max_workers=n) as ex:
            fs=[ex.submit(self.one,i,u,out) for i,u in enumerate(urls)]
            for f in as_completed(fs):
                try:f.result()
                except Exception as e:self.sig.log.emit(str(e))
        self.sig.done.emit()
    def one(self,i,url,out):
        if self.stop.is_set(): self.sig.update.emit(i,'已取消',''); return
        ff=shutil.which('ffmpeg') or str(Path(sys.executable).parent/'ffmpeg.exe')
        fp=shutil.which('ffprobe') or str(Path(sys.executable).parent/'ffprobe.exe')
        if not Path(ff).exists() or not Path(fp).exists(): raise RuntimeError('程序目录缺少 FFmpeg 组件。请使用 GitHub 构建包（会自动携带）。')
        temp=out/'_temp'; temp.mkdir(exist_ok=True)
        self.sig.update.emit(i,'解析/下载中','')
        opts={'outtmpl':str(temp/f'{i:04d}_%(id)s.%(ext)s'),'format':'bestvideo+bestaudio/best','merge_output_format':'mp4','noplaylist':True,'quiet':True,'retries':3,'ffmpeg_location':str(Path(ff).parent)}
        with yt_dlp.YoutubeDL(opts) as ydl: info=ydl.extract_info(url,download=True); fname=ydl.prepare_filename(info)
        src=Path(fname)
        if not src.exists():
            candidates=list(temp.glob(f'{i:04d}_*'))
            if not candidates: raise RuntimeError('下载文件未找到')
            src=candidates[0]
        # probe dimensions
        p=subprocess.run([fp,'-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','csv=s=x:p=0',str(src)],capture_output=True,text=True)
        if p.returncode: raise RuntimeError('读取视频尺寸失败：'+p.stderr[-300:])
        w,h=map(int,p.stdout.strip().split('x')); ratio='16/9' if h>w else '4/3'
        vf=f"crop=w='if(gte(iw/ih,{ratio}),ih*{ratio},iw)':h='if(gte(iw/ih,{ratio}),ih,iw/({ratio}))':x=(iw-ow)/2:y=(ih-oh)/2,setsar=1"
        title=re.sub(r'[\\/:*?"<>|]','_',info.get('title') or f'video_{i+1}')[:80]
        dest=out/f'{title}_{i+1:03d}.mp4'
        self.sig.update.emit(i,'转换中',f'{w}×{h} → {ratio}')
        cmd=[ff,'-y','-i',str(src),'-vf',vf,'-map','0:v:0','-map','0:a?','-c:v','libx264','-preset','medium','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',str(dest)]
        p=subprocess.run(cmd,capture_output=True,text=True)
        if p.returncode: raise RuntimeError('转换失败：'+p.stderr[-700:])
        self.sig.update.emit(i,'完成',f'{w}×{h} → {ratio} | {dest.name}'); self.sig.log.emit('完成：'+str(dest))
        try:src.unlink(missing_ok=True)
        except:pass
    def cancel(self): self.stop.set(); self.stopbtn.setEnabled(False); self.sig.log.emit('已请求停止；正在进行的下载/转码可能完成当前步骤后退出。')
    def update_row(self,i,s,d): self.table.setItem(i,2,QTableWidgetItem(s)); self.table.setItem(i,3,QTableWidgetItem(d))
    def log(self,s): self.logs.append(s)
    def finished(self): self.start.setEnabled(True); self.stopbtn.setEnabled(False); self.running=False; self.log('批次处理结束。')

if __name__=='__main__':
    app=QApplication(sys.argv); app.setStyle('Fusion'); w=Window(); w.show(); sys.exit(app.exec())
