'''一次动画师进程的寿命、指令答复与原生诊断转发。

本仓没有原生构建链，native/bin 下不会出现 dsh-cua-animator；这个模块只有在
别的构建产物恰好放在那个位置时才会真正拉起进程，否则调用方根本不会走到这里。'''
from __future__ import annotations
lazy import json,os,platform,re,threading
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from ...工具.线程调度 import 线程调度器,线程调度错误
lazy from .异常 import 动画错误,动画师已退出错误,动画师诊断错误,动画师拒绝错误
lazy from ...子进程.子进程 import 启动规格,三路输入输出
if 仅类型检查:
    from ...子进程.子进程 import 子进程运行时,句柄
__all__=['动画师','动画师可执行路径','原生架构']

诊断尾字节=65536#意外退出时留给宿主的标准误尾部
诊断行上限=256#原生诊断都是短 ASCII 行，更长的行不当诊断
解包目录=re.compile(r'([\\/])app\.asar(?=[\\/])')#桌面版把程序解包在 app.asar 旁边
已知诊断=(
    'NATIVE_TRACKING_SYMBOLS','NATIVE_TRACKING_SUBSCRIBE','NATIVE_TRACKING_SELECT',
    'NATIVE_TRACKING_HOOK','NATIVE_BORDER','NATIVE_BORDER_WINDOW',
    'NATIVE_FEEDBACK_CAPTURE','NATIVE_FEEDBACK_POINTER','NATIVE_FEEDBACK_BORDER',
    'NATIVE_FEEDBACK_INPUT','CUA border',
)#原生侧会报的警告种类，每种每个进程只转一次

def 原生架构()->str:
    '本机 CPU 架构收成原生件的目录名'
    机器=platform.machine().lower()
    if 机器 in ('arm64','aarch64'):
        return 'arm64'
    if 机器 in ('x86_64','amd64','x64'):
        return 'x64'
    return 机器

def 动画师可执行路径(包根:str,平台:str,架构:str)->str:
    '这个平台的动画师程序路径。打包版里指向 app.asar 旁边解包的那一份'
    名称='dsh-cua-animator.exe' if 平台=='win32' else 'dsh-cua-animator'
    路径=os.path.join(包根,'native','bin',平台+'-'+架构,名称)
    return 解包目录.sub(r'\1app.asar.unpacked',路径)

class 待答记录:
    '一条还没落定的指令。回调为空表示发送方在原地等这条答复'

    def __init__(自身,请求号:int,回调:可调用|None=None):
        '等的一方看完成与错误，不等的一方只在回调里收结果'
        自身.编号=请求号
        自身.完成=threading.Event()
        自身.错误=None
        自身.回调=回调
        自身.锁=threading.Lock()
        自身.已落定=False#写失败、进程收尾、答复都会来落定一次，只认第一次

    def 兑现(自身):
        '动画师答复了这条指令'
        with 自身.锁:
            if 自身.已落定:
                return
            自身.已落定=True
        回调=自身.回调
        if 回调 is not None:
            回调(None)
            return
        自身.完成.set()

    def 拒绝(自身,错误:动画错误):
        '这条指令不会再有答复'
        with 自身.锁:
            if 自身.已落定:
                return
            自身.已落定=True
            自身.错误=错误
        回调=自身.回调
        if 回调 is not None:
            回调(错误)
            return
        自身.完成.set()

class 运行记录:
    '一次动画师进程，以及它名下还没答复的指令'

    def __init__(自身,句柄:句柄):
        '标准输入由调用方检查过非空'
        自身.句柄=句柄
        自身.标准输入=句柄.标准输入
        自身.待答={}
        自身.写锁=threading.Lock()#整行写完才能写下一行，否则两条指令会在一根管道上交错
        自身.已退出=threading.Event()
        自身.停止完成=threading.Event()
        自身.已开始停止=False#不再接新指令。坏答复、期限到点、释放都会置位
        自身.结束已发起=False#真正开始停进程了，后来者等停止完成
        自身.诊断尾部=''

class 动画师:
    '一个动画师进程的寿命与指令答复。指令是带数字 id 的 JSON 行，答复按 id 对上'

    def __init__(自身,子进程:子进程运行时,可执行文件:str,宽限毫秒:int,报告:可调用):
        '记下进程所有者、程序、停进程的宽限和诊断出口'
        自身._子进程=子进程
        自身._可执行文件=可执行文件
        自身._宽限毫秒=宽限毫秒
        自身._报告=报告
        自身._锁=threading.Lock()
        自身._当前=None
        自身._序号=0
        自身._已释放=False

    @property
    def 运行中(自身)->bool:
        '是否有一个还没开始停止、也还没退出的动画师进程'
        运行=自身._当前
        if 运行 is None:
            return False
        return not 运行.已开始停止 and not 运行.已退出.is_set()

    def 请求答复(自身,消息:dict,期限毫秒:int):
        '''发一条指令并等答复，进程不在就先拉起。

        期限由调用方给：指针动画是上游规定的两倍 timeoutMs，到点即认为动画师卡死。
        停进程放在 D2 线程上，等答复的一方拿到失败就走，不陪着等它收尸。'''
        待答,运行=自身._登记(消息,None)
        if not 待答.完成.wait(期限毫秒/1000):
            自身.拒绝待答(运行)
            自身._后台停止(运行)
        with 自身._锁:
            运行.待答.pop(待答.编号,None)
        if 待答.错误 is not None:
            raise 待答.错误
        return None

    def 提交(自身,消息:dict,回调:可调用):
        '发一条不等答复的指令。答复到了、被拒了、或进程没了，才在读线程上回调一次'
        自身._登记(消息,回调)
        return None

    def 停止(自身,运行:运行记录):
        '''拒绝它没答复的指令，结束进程并等整棵进程树退出。

        先关标准输入，那是协议自己的退出请求。句柄来自本地子进程运行时：杀死 在宽限内
        发 TERM、宽限到了升级成 KILL，等待退出 证明整棵进程树已空。两句合起来保证拆除
        有界；停不下来只记一条日志，不抛：拆除路径不允许抛。'''
        自身.拒绝待答(运行)
        with 自身._锁:
            发起=not 运行.结束已发起
            运行.结束已发起=True
        if not 发起:
            运行.停止完成.wait()
            return
        try:
            try:
                运行.标准输入.close()
            except (OSError,ValueError):
                pass#进程已经走了，关管道必然失败，结局由退出观察收尾
            运行.句柄.杀死()
            if 运行.句柄.等待退出() is False:
                自身._报告(动画错误('动画师的进程树没有退出'))
        except Exception as 错误:
            自身._报告(动画错误('动画师没有停下来',错误))
        finally:
            自身._收尾(运行)
            运行.停止完成.set()

    def 释放(自身):
        '不再接收指令，停掉动画师并等它退出。拆除路径不抛，失败只报给宿主'
        with 自身._锁:
            自身._已释放=True
            运行=自身._当前
        if 运行 is None:
            return
        自身.停止(运行)

    def 拒绝待答(自身,运行:运行记录):
        '关上这条进程的收指令入口，并拒绝它没答复的指令'
        with 自身._锁:
            运行.已开始停止=True
            待答列表=list(运行.待答.values())
            运行.待答.clear()
        for 待答 in 待答列表:
            待答.拒绝(动画师已退出错误('动画师已经停止'))

    def _登记(自身,消息:dict,回调:可调用|None)->tuple:
        '分配请求号、写下这一行，交回这条待答与它所属的进程'
        # 拉起与分配请求号在同一把锁里，两条线程不会各拉起一个进程
        with 自身._锁:
            if 自身._已释放:
                raise 动画师已退出错误('动画师已经拆除，不再接收指令')
            运行=自身._当前
            if 运行 is None or 运行.已开始停止 or 运行.已退出.is_set():
                运行=自身._启动()
                自身._当前=运行
            自身._序号+=1
            请求号=自身._序号
            待答=待答记录(请求号,回调)
            运行.待答[请求号]=待答
        行=(紧凑json编码(dict(消息,id=请求号))+'\n').encode('utf-8')
        写失败=None
        with 运行.写锁:
            try:
                运行.标准输入.write(行)
                运行.标准输入.flush()
            except (OSError,ValueError) as 错误:
                写失败=错误#进程已经走了，这一行没有送达
        if 写失败 is not None:
            with 自身._锁:
                运行.待答.pop(请求号,None)
            待答.拒绝(动画师已退出错误('动画师已经退出，指令没有送达',写失败))
        return 待答,运行

    def _后台停止(自身,运行:运行记录):
        '在 D2 线程上停掉进程，不压住已经拿到失败的那一方'
        def 停止体():
            '在 D2 上跑完整的停止路径'
            自身.停止(运行)
        try:
            线程调度器.启动线程('D2',停止体,'动画师停止')
        except 线程调度错误 as 错误:
            自身._报告(动画错误('动画师的停止线程起不来',错误))#进程留着由拆除路径再停

    def _启动(自身)->运行记录:
        '拉起一个动画师进程，并为标准输出、标准误、退出各起一条观察线程'
        句柄=自身._子进程.启动(启动规格(
            (自身._可执行文件,),
            os.path.dirname(自身._可执行文件),
            三路输入输出('pipe','pipe','pipe'),
            自身._宽限毫秒,
        ))
        if 句柄.标准输入 is None or 句柄.标准输出 is None or 句柄.标准错误 is None:
            raise 动画错误('动画师要求三路都用管道')
        运行=运行记录(句柄)

        def 盯退出():
            '等直接进程退出；不是本插件停的且结局异常时，连同标准误尾部报给宿主'
            句柄.完成.wait()
            if not 运行.已开始停止:
                结局=句柄.退出事实[0]
                if 结局.退出码!=0 or 结局.信号 is not None:
                    尾部='：'+运行.诊断尾部 if 运行.诊断尾部 else ''
                    自身._报告(动画师已退出错误(
                        '动画师异常退出（'+str(结局.退出码)+'，'+str(结局.信号)+'）'+尾部))
            自身._收尾(运行)

        def 读标准输出():
            '一行一条答复。读不懂的那一行会让所有待答失去下文，所以当场停掉进程'
            while True:
                行=句柄.标准输出.readline()
                if not 行 or not 行.endswith(b'\n'):
                    break#没有换行的尾片段不是一条完整答复
                try:
                    文本=行[:-1].decode('utf-8')
                except UnicodeDecodeError:
                    自身.停止(运行)
                    return
                自身._答复(运行,文本)

        def 读标准误():
            '每种已知警告每个进程报一次，最近 64 KiB 留着给意外退出'
            未知=set(已知诊断)
            尾部=b''
            片段=''
            while True:
                块=句柄.标准错误.read1(65536)
                if not 块:
                    break
                尾部=(尾部+块)[-诊断尾字节:]
                运行.诊断尾部=尾部.decode('utf-8','replace')
                文本=片段+块.decode('utf-8','replace')
                完整=文本.rfind('\n')+1#半个行留到下一块再拼
                片段=文本[完整:完整+诊断行上限+1]
                for 行 in 文本[:完整].split('\n'):
                    分隔=行.find(': ')
                    if 分隔<0 or len(行)>诊断行上限:
                        continue
                    种类=行[:分隔]
                    if 种类 not in 未知:
                        continue
                    未知.discard(种类)
                    自身._报告(动画师诊断错误(行.rstrip()))

        try:
            线程调度器.启动线程('D2',读标准输出,'动画师标准输出')
            线程调度器.启动线程('D2',读标准误,'动画师标准误')
            线程调度器.启动线程('D2',盯退出,'动画师退出')
        except 线程调度错误 as 错误:
            # 调度器已关闭。没有退出观察的进程之后没人收尸，就地发信号收掉再抛
            句柄.杀死()
            raise 动画错误('动画师的观察线程起不来',错误)
        return 运行

    def _答复(自身,运行:运行记录,文本:str):
        '按 id 兑现一条待答。形状不对的答复直接停掉进程'
        回复=None
        try:
            回复=json.loads(文本)
        except ValueError:
            回复=None
        if not isinstance(回复,dict) or not isinstance(回复.get('id'),int) or isinstance(回复.get('id'),bool):
            自身.停止(运行)
            return
        if len(set(回复)-{'id','error'})>0:
            自身.停止(运行)
            return
        if 'error' in 回复 and not isinstance(回复['error'],str):
            自身.停止(运行)
            return
        with 自身._锁:
            待答=运行.待答.pop(回复['id'],None)
        if 待答 is None:
            return#这条已经按期限停掉，答复来晚了
        if 'error' not in 回复:
            待答.兑现()
            return
        待答.拒绝(动画师拒绝错误(回复['error']))

    def _收尾(自身,运行:运行记录):
        '忘掉这次进程，并拒绝它没答复的指令'
        with 自身._锁:
            运行.已退出.set()
            if 自身._当前 is 运行:
                自身._当前=None
            待答列表=list(运行.待答.values())
            运行.待答.clear()
        for 待答 in 待答列表:
            待答.拒绝(动画师已退出错误('动画师已经退出'))
