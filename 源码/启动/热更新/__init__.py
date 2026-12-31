'串行化的模块与配置档重载，配置档是可安装插件的工作目录。暂存网址是待处理模块，应重载网址是这次接受的，入口依赖是进程入口。'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import copy,os,sys,threading
from pydantic import BaseModel,ConfigDict,Field
from ...基础设施.通用工具 import 路径转正斜杠,相对正斜杠路径,紧凑json编码
from watchfiles import watch as 监视变化,Change as 变化种类
from ...依赖.cordis import 服务
from ...依赖.工具 import 路径转文件url,文件url转路径
from ...依赖.hmr import 通配命中 as 匹配通配
from . import 异常,监视配置,模块文件
from .监视配置 import 上下文路径登记
from ..app启动 import 启动错误
from ..app启动 import (
    读取配置清单,配置补丁路径,加载可选补丁,加载配置目录,
    应用数据补丁,未激活条目,激活诊断,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文,纤程运行时

__all__=['热更新','重载记录']

监视防抖毫秒=100
事件对照={#watchfiles 变化种类到中文事件名
    变化种类.added:'新增',
    变化种类.modified:'修改',
    变化种类.deleted:'删除',
}

class 热更新路径工具:
    '热更新监视与派发用的文件路径'
    @staticmethod
    def 规范路径(文件名:str)->str:
        '按真实路径规范文件名；缺失时沿父目录回溯再拼回'
        try:
            return os.path.realpath(文件名)
        except OSError as 错误:
            if getattr(错误,'errno',None) not in (2,3) and getattr(错误,'winerror',None)!=2:#非缺失
                raise
            父目录=os.path.dirname(文件名)
            if 父目录==文件名:
                raise
            return os.path.normpath(os.path.join(热更新路径工具.规范路径(父目录),os.path.basename(文件名)))

class 重载记录:
    '一个待热更新插件的入口网址与运行时'
    def __init__(自身,入口网址:str,运行时:纤程运行时):
        '保存入口网址与它的插件运行时'
        自身.入口网址=入口网址
        自身.运行时=运行时

class 缓存备份:
    '一轮热更新里从 sys.modules 摘下的模块，失败时按原名放回去'
    def __init__(自身):
        自身.模块表={}

    def 摘掉模块(自身,网址:str):
        '按文件路径摘掉已加载模块'
        try:
            规范=os.path.normpath(os.path.abspath(文件url转路径(网址)))
        except Exception:
            return
        for 模块名,模块 in list(sys.modules.items()):
            文件=getattr(模块,'__file__',None)
            if isinstance(文件,str) and os.path.normpath(os.path.abspath(文件))==规范:
                自身.模块表[模块名]=模块
                del sys.modules[模块名]

    def 回滚模块(自身):
        '把摘下的模块放回 sys.modules'
        for 模块名,模块 in 自身.模块表.items():
            sys.modules[模块名]=模块

class 热更新配置(BaseModel):
    '热更新的监视范围与防抖。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    基准:str|None=Field(None,alias='base',description='监视基准目录，省略表示进程工作目录')
    根:tuple[str,...]=Field(('.',),alias='root',description='相对基准的监视根')
    忽略:tuple[str,...]=Field(('**/__pycache__','**/.*','cache','data'),alias='ignored',description='忽略模式')
    防抖毫秒:int=Field(100,alias='debounce',ge=0,description='同一拍的多次变更合并窗口')


class 热更新(服务):
    '监视源文件与配置档补丁，串行重载受影响的插件入口'
    Config=热更新配置#Cordis Config 槽

    def __init__(自身,上下文:上下文,配置:热更新配置):
        '登记 hmr 服务并解析基准目录'
        服务.__init__(自身,上下文,'hmr')#服务键线协议
        自身.配置=配置
        自身.拥有上下文=上下文
        自身.__dict__[服务.初始化]=自身.初始化#依赖就绪后再监视
        基准=配置.基准
        基准网址=getattr(上下文,'基准网址',None)
        if 基准网址:
            文本=str(基准网址)
            根目录=文件url转路径(文本) if 文本.startswith('file:') else os.path.abspath(文本)
        else:
            根目录=os.getcwd()
        自身.基准目录=os.path.normpath(os.path.join(根目录,基准 or '.'))
        自身.配置路径集=set()
        自身.暂存网址集=set()
        自身.入口依赖集=set()
        自身.应重载网址集=set()
        自身.排除网址集=set()
        自身.监视器停止=None
        自身.监视线程=None
        自身.队列锁=threading.Lock()
        自身.事务本地=threading.local()
        自身.应用就绪事件=threading.Event()
        自身.应用就绪值=True
        自身.应用就绪事件.set()
        自身.获取外层栈=lambda:[]#省略 HMR 帧

    def 独占执行(自身,操作:可调用)->object:
        '串行化调用方变更与自动重载路径；禁止嵌套'
        if getattr(自身.事务本地,'执行中',False):
            raise RuntimeError('HMR 事务不能嵌套')
        with 自身.队列锁:
            自身.事务本地.执行中=True
            try:
                return 操作()
            finally:
                自身.事务本地.执行中=False

    def 运行重载(自身,操作:可调用)->object:
        '等到应用就绪后独占执行重载'
        while not 自身.应用就绪值:
            自身.应用就绪事件.wait()
            if not 自身.应用就绪值:
                自身.应用就绪事件.clear()#避免门闩仍开着空转
        return 自身.独占执行(操作)

    def 处于事务中(自身)->bool:
        '当前线程是否正处于 HMR 事务内'
        return getattr(自身.事务本地,'执行中',False) is True

    def 监视配置(自身,文件名:str,刷新:可调用)->可调用:
        '经独占队列监视一条配置路径；返回拆除器'
        解析=os.path.abspath(文件名)
        路径列表=[解析,热更新路径工具.规范路径(文件名)]
        if any(路径 in 自身.配置路径集 for 路径 in 路径列表):
            raise RuntimeError('配置路径已登记')
        for 路径 in 路径列表:
            自身.配置路径集.add(路径)
        try:
            def 刷新体():
                '把刷新送进独占重载队列'
                自身.运行重载(刷新)
            上下文=自身.拥有上下文
            刷新回调=刷新体
            是否事务=自身.处于事务中
            if 是否事务 is None:
                def 非事务()->bool:
                    '默认不在事务内'
                    return False
                是否事务=非事务
            根=os.path.dirname(文件名)
            深度=0
            while True:
                try:
                    if not os.path.exists(根):
                        raise FileNotFoundError(根)
                    if not os.path.isdir(根):
                        raise OSError('配置监视的父路径不是目录')
                    规范根=os.path.realpath(根)
                    相对=os.path.relpath(文件名,根)
                    目标={'filename':os.path.normpath(os.path.join(规范根,相对)),'root':规范根,'depth':深度}
                    break
                except FileNotFoundError:
                    父目录=os.path.dirname(根)
                    if 父目录==根:
                        raise
                    根=父目录
                    深度+=1
            上下文键=id(上下文)
            if 上下文键 not in 上下文路径登记:
                上下文路径登记[上下文键]=set()
            if 目标['filename'] in 上下文路径登记[上下文键]:
                raise OSError('配置路径已登记')
            上下文路径登记[上下文键].add(目标['filename'])
            脏=threading.Event()
            停止=threading.Event()
            运行锁=threading.Lock()
            上次=None

            def 观测路径()->tuple|None:
                '读目标文件的存在与修改时间'
                候选=(文件名,目标['filename'])
                for 路径 in 候选:
                    try:
                        状态=os.stat(路径)
                        return (路径,状态.st_mtime_ns)
                    except FileNotFoundError:
                        continue
                return None

            def 刷新循环():
                '脏位串行刷新。单次刷新失败留下监视，不让这条线程退出'
                nonlocal 上次
                while not 停止.is_set():
                    脏.wait(0.25)
                    if 停止.is_set():
                        return
                    当前=观测路径()
                    变化=当前!=上次
                    上次状态=上次
                    if 变化:
                        上次=当前
                        if 上次状态 is None and 上次 is None:
                            脏.clear()
                            continue
                        脏.set()
                    if not 脏.is_set():
                        continue
                    with 运行锁:
                        while 脏.is_set():
                            脏.clear()
                            try:
                                刷新回调()
                            except Exception as 错误:
                                日志=getattr(上下文,'日志',None)
                                if 日志 is not None:
                                    日志.警告('配置重载失败')
                                    日志.警告(错误)
                                else:
                                    sys.stderr.write(f'配置重载失败: {错误}\n')

            刷新线程=threading.Thread(target=刷新循环,daemon=True)
            刷新线程.start()
            def 拆除监视():
                '关闭监视并按事务标志排空当前刷新'
                停止.set()
                刷新线程.join()
                上下文路径登记[上下文键].discard(目标['filename'])
                if not 是否事务():
                    with 运行锁:
                        pass
            def 登记体()->可调用:
                '交出拆除器供纤程在卸载时调用'
                return 拆除监视
            拆除=上下文.副作用(登记体,'hmr.watchConfig()')
            def 包装拆除():
                '拆除监视并释放路径占用'
                拆除()
                for 路径 in 路径列表:
                    自身.配置路径集.discard(路径)
            return 包装拆除
        except BaseException:
            for 路径 in 路径列表:
                自身.配置路径集.discard(路径)
            raise

    def 初始化(自身):
        '打开配置档与模块监视；yield 拆除器'
        def 清理():
            '关闭主监视并排空独占队列'
            if 自身.监视器停止 is not None:
                自身.监视器停止.set()
            if 自身.监视线程 is not None and 自身.监视线程.is_alive():
                自身.监视线程.join()
            if not 自身.处于事务中():
                with 自身.队列锁:#占锁即排空
                    pass
        yield 清理#先交拆除
        配置档=自身.拥有上下文.获取服务('profileContext',False)
        if 配置档 is None:
            配置档=getattr(自身.拥有上下文,'profileContext',None)
        if 配置档 is not None:
            就绪=自身.拥有上下文.获取服务('appReady',False)
            if 就绪 is None:
                raise RuntimeError('配置档热更新需要应用就绪')
            自身.应用就绪值=False
            自身.应用就绪事件.clear()
            def 当就绪():
                '应用已就绪后放行等待中的重载'
                自身.应用就绪值=True
                自身.应用就绪事件.set()
            就绪.onReady(当就绪)#订阅留着，不在拆除时把等待中的重载改成跳过
            清单路径=os.path.join(配置档['dir'],'pyproject.toml')
            补丁文件=[配置档['patchPath'],配置补丁路径(配置档['home'])]#两层用户补丁，yml 或同名 json
            上次输入=None
            上次组合包=[紧凑json编码(list(配置档.get('startedBundles') or []))]
            def 读配置档补丁()->list:
                '内联读当前组合包层与用户补丁'
                配置=加载配置目录('dsh',配置档['dir'],配置档['installAnchor'],{'userLayer':False})#无用户层
                层补丁=[]
                for 配置层 in 配置.get('layers') or []:
                    层补丁.extend(配置层.get('patches') or [])
                用户=加载可选补丁('dsh',配置档['patchPath']) or []
                主目录=加载可选补丁('dsh',配置补丁路径(配置档['home'])) or []#主目录层，yml 或同名 json
                补丁=copy.deepcopy(层补丁+用户+主目录+list(配置档.get('overlays') or []))#脱离
                return 补丁
            def 应用补丁(补丁:list):
                '把补丁打到已读入的条目上，再等待激活诊断'
                应用数据补丁(自身.拥有上下文.根,补丁,'dsh')
                加载器=自身.拥有上下文.获取服务('加载器',False)
                if 加载器 is not None:
                    加载器.等待()
                    for 插件配置 in 加载器.列出插件配置():
                        纤程=插件配置.纤程
                        if 纤程 is not None:
                            try:
                                纤程.等待()
                            except Exception:#不打断
                                pass
                失败=未激活条目(自身.拥有上下文.根)
                if len(失败)>0:
                    raise 启动错误(激活诊断('dsh','warning',失败).rstrip())
            def 刷新配置档(仅清单:bool):
                '清单或补丁变化时重读并应用'
                nonlocal 上次输入
                组合包=紧凑json编码((((读取配置清单('dsh',配置档['dir']).get('dsh') or {}).get('profile') or {}).get('bundles') or []))
                if 仅清单 and 组合包==上次组合包[0]:
                    return
                片段=[组合包]
                for 文件 in 补丁文件:
                    try:
                        with open(文件,'r',encoding='utf-8') as 句柄:
                            片段.append(句柄.read())
                    except FileNotFoundError:
                        片段.append(None)
                输入=紧凑json编码(片段)
                if 输入==上次输入:
                    return
                补丁=读配置档补丁()
                应用补丁(补丁)
                上次输入=输入
                上次组合包[0]=组合包
            for 文件 in 补丁文件:
                自身.监视配置(文件,lambda 文件=文件:刷新配置档(False))
            自身.监视配置(清单路径,lambda:刷新配置档(True))
        监视根表=list(自身.配置.根)
        if 自身.配置.基准:
            自身.所属上下文.日志.信息('watching %o in %s',监视根表,自身.基准目录)
        else:
            自身.所属上下文.日志.信息('watching %o',监视根表)
        监视基准=os.path.realpath(自身.基准目录)
        自身.入口依赖集=自身.收集框架依赖()
        if len(监视根表)>0:
            自身.打开主监视(监视基准,监视根表)

    def 收集框架依赖(自身)->set:
        '进程入口文件一变就整进程退出。importlib 没有模块依赖图，不再从入口向外爬'
        if len(sys.argv)<1 or not sys.argv[0]:
            return set()
        return {路径转文件url(os.path.abspath(sys.argv[0]))}

    def 打开主监视(自身,监视基准:str,监视根表:list):
        '在后台线程监视模块根，变更经防抖进入独占队列'
        自身.监视器停止=threading.Event()
        忽略模式=list(自身.配置.忽略)
        变更路径集=set()
        变更锁=threading.Lock()
        def 触发派发():
            '防抖后把变更路径集交给独占队列'
            with 变更锁:
                批次=set(变更路径集)
                变更路径集.clear()
            自身.派发变更(监视基准,批次)
        防抖派发=自身.所属上下文.防抖(触发派发,自身.配置.防抖毫秒)
        def 忽略路径(绝对路径:str)->bool:
            '任一忽略模式命中相对路径时为真'
            try:
                相对=相对正斜杠路径(绝对路径,监视基准)
            except ValueError:#跨盘
                return True
            return any(匹配通配(相对,忽略式) for 忽略式 in 忽略模式)
        def 现存根()->list:
            '仍存在的绝对监视根'
            结果=[]
            for 监视根 in 监视根表:
                绝对=监视根 if os.path.isabs(监视根) else os.path.join(监视基准,监视根)
                绝对=os.path.abspath(绝对)
                if os.path.exists(绝对):
                    结果.append(绝对)
            return 结果
        def 循环():
            '内核监视循环'
            while not 自身.监视器停止.is_set():
                现存路径=现存根()
                if not 现存路径:
                    自身.监视器停止.wait(0.5)
                    continue
                try:
                    for 批次 in 监视变化(*现存路径,stop_event=自身.监视器停止,debounce=监视防抖毫秒):
                        for 种类,路径 in 批次:
                            if 忽略路径(路径):
                                continue
                            if 种类==变化种类.deleted and os.path.isdir(路径):
                                continue
                            try:
                                相对=os.path.relpath(os.path.abspath(路径),监视基准)
                            except ValueError:#跨盘
                                continue
                            with 变更锁:
                                变更路径集.add(路径转正斜杠(相对))
                            防抖派发()
                except Exception as 错误:
                    if 自身.监视器停止.is_set():
                        return
                    自身.所属上下文.日志.警告(错误)
                    自身.监视器停止.wait(监视防抖毫秒/1000)#避空转
        自身.监视线程=threading.Thread(target=循环,daemon=True)
        自身.监视线程.start()

    def 派发变更(自身,监视基准:str,批次:set):
        '把一批路径变更分类为 Include 刷新、模块暂存或整进程退出'
        def 线程入口():
            '独占体内处理'
            #配置路径交给精确监视，入口文件只跳过不退出进程，已加载模块先放进暂存。
            包含树集=set()
            加载器=自身.所属上下文.加载器
            for 相对 in 批次:
                文件名=热更新路径工具.规范路径(os.path.join(监视基准,相对))
                配置文件名=os.path.abspath(os.path.join(自身.基准目录,相对))
                if 文件名 in 自身.配置路径集 or 配置文件名 in 自身.配置路径集:
                    continue
                网址=路径转文件url(文件名)
                if 网址 in 自身.入口依赖集:
                    continue
                if 自身.判断文件已加载(文件名):
                    自身.暂存网址集.add(网址)
                    continue
                命中包含=None
                for 插件配置 in 加载器.列出插件配置():
                    子树=getattr(插件配置,'子树',None)
                    if 子树 is None:
                        continue
                    子文件=getattr(子树,'文件名',None)
                    if 子文件 in (文件名,配置文件名):
                        命中包含=子树
                        break
                if 命中包含 is not None:
                    包含树集.add(命中包含)
                else:
                    自身.所属上下文.广播('hmr/change',网址)

            #Include 树当场刷新；有暂存模块就部分重载，最后等加载器结算。
            if len(包含树集)==0 and len(自身.暂存网址集)==0:
                return
            for 包含 in 包含树集:
                包含.刷新()
            if len(自身.暂存网址集)>0:
                try:
                    自身.部分重载()
                finally:
                    自身.暂存网址集=set()
            加载器.等待()
        try:
            自身.运行重载(线程入口)
        except Exception as 错误:
            自身.所属上下文.日志.警告(错误)

    def 判断文件已加载(自身,文件名:str)->bool:
        '这个路径是不是某个已导入模块的 __file__'
        规范=os.path.normpath(os.path.abspath(文件名))
        for 模块 in list(sys.modules.values()):
            文件=getattr(模块,'__file__',None)
            if isinstance(文件,str) and os.path.normpath(os.path.abspath(文件))==规范:
                return True
        return False

    def 分析变更(自身):
        '接受直接改过、且不属于进程入口的模块'
        自身.排除网址集=set(自身.入口依赖集)
        自身.应重载网址集=set(自身.暂存网址集)-自身.排除网址集

    def 解析说明符(自身,说明符:str,父网址:object)->str:
        '把插件名或路径解析成 file URL。裸名按文件、py 文件、包入口的顺序找'
        if 说明符.startswith('file:') or '://' in 说明符:
            return 说明符
        if os.path.isabs(说明符) and os.path.exists(说明符):
            return 路径转文件url(说明符)
        父路径=文件url转路径(str(父网址)) if 父网址 and str(父网址).startswith('file:') else (str(父网址) if 父网址 else os.getcwd())
        if os.path.isfile(父路径):
            父路径=os.path.dirname(父路径)
        候选根=os.path.abspath(os.path.join(父路径,说明符))
        for 候选 in (候选根,候选根+'.py',os.path.join(候选根,'__init__.py')):
            if os.path.isfile(候选):
                return 路径转文件url(候选)
        return 路径转文件url(候选根)

    def 部分重载(自身):
        '清掉应重载网址集的模块缓存，用新代码重挂受影响的插件'
        #没有待重载插件就清掉暂存并返回。
        自身.分析变更()
        待重载插件表=自身.收集待重载插件()
        if not 待重载插件表:
            自身.暂存网址集=set()
            return

        #先摘掉模块缓存再导入；导入失败只回滚缓存。
        备份=缓存备份()
        for 网址 in 自身.应重载网址集:
            备份.摘掉模块(网址)
        新插件表={}
        try:
            for 信息 in 待重载插件表.values():
                导出=自身.所属上下文.加载器.导入(信息.入口网址,自身.获取外层栈)
                新插件表[信息.入口网址]=自身.所属上下文.加载器.取出默认导出(导出)
        except Exception as 原因:
            构建错误=getattr(原因,'errors',None)
            是构建失败=isinstance(构建错误,list) and len(构建错误)>0
            if 是构建失败:
                for 错误项 in 构建错误:
                    if not isinstance(错误项,dict) or 'text' not in 错误项 or not isinstance(错误项['text'],str):
                        是构建失败=False
                        break
            if not 是构建失败:
                自身.所属上下文.日志.警告(原因)
            else:
                for 错误项 in 原因.errors:
                    位置=错误项['location'] if 'location' in 错误项 else None
                    if 位置 is None:
                        自身.所属上下文.日志.警告(错误项['text'])
                        continue
                    try:
                        with open(位置['file'],'r',encoding='utf-8') as 文件:
                            源码=文件.read()
                        源码各行=源码.splitlines()
                        行号=位置['line']
                        列号=位置['column']
                        消息=错误项['text']
                        起始=max(0,行号-2)
                        结束=min(len(源码各行),行号+1)
                        行号宽=len(str(max(结束,1)))
                        片段=[]
                        for 下标 in range(起始,结束):
                            是当前行=下标+1==行号
                            片段.append(f"{'>' if 是当前行 else ' '} {str(下标+1).rjust(行号宽)} | {源码各行[下标]}")
                            if 是当前行:
                                片段.append('  '+' '*行号宽+' | '+' '*(max(列号,1)-1)+'^ '+消息)
                        代码框='\n'.join(片段)
                        自身.所属上下文.日志.警告(代码框)
                    except OSError as 打开原因:
                        自身.所属上下文.日志.警告(打开原因)
                    except KeyError as 打开原因:
                        自身.所属上下文.日志.警告(打开原因)
            备份.回滚模块()
            raise

        #替换中途失败则回滚缓存，并拆掉已挂上的新插件、装回旧插件。
        换过的插件=[]
        try:
            for 旧插件,信息 in 待重载插件表.items():
                if 信息.运行时 is None:
                    continue
                自身.替换一个插件(旧插件,信息,新插件表[信息.入口网址])
                换过的插件.append((旧插件,信息))
        except Exception:
            备份.回滚模块()
            for 旧插件,信息 in 换过的插件:
                try:
                    自身.所属上下文.注册表.删除(新插件表[信息.入口网址])
                    自身.重挂纤程(旧插件,信息.运行时)
                except Exception as 错误:
                    自身.所属上下文.日志.警告(错误)
            raise

        #树结算后广播，再清暂存。
        自身.所属上下文.加载器.等待()
        自身.所属上下文.广播('hmr/reload',待重载插件表)
        自身.暂存网址集=set()

    def 收集待重载插件(自身)->dict:
        '找出入口模块落在应重载网址集依赖里的插件'
        #按所在树的基准网址把插件名分组，没有基准就拒绝。
        分组={}
        for 插件配置 in 自身.所属上下文.加载器.列出插件配置():
            父组=getattr(插件配置,'父组',None)
            if 父组 is None:
                continue
            树=getattr(父组,'所属树',None)
            if 树 is None:
                continue
            基准=getattr(树.所属上下文,'基准网址',None)
            if 基准 is None:
                raise RuntimeError('HMR 入口树没有基准网址')
            分组.setdefault(基准,set()).add(插件配置.选项.get('name'))

        #应重载网址先收成规范路径，解析失败的地址跳过。
        接受路径=set()
        for 网址 in 自身.应重载网址集:
            try:
                接受路径.add(os.path.normpath(os.path.abspath(文件url转路径(网址))))
            except Exception:
                continue

        #入口落在这些路径里才记入待重载；外部模块和没有运行时的跳过。
        待重载插件表={}
        for 基准网址,插件名集 in 分组.items():
            for 名称 in 插件名集:
                if not 名称:
                    continue
                try:
                    网址=自身.解析说明符(名称,基准网址)
                    if '/site-packages/' in 网址.replace('\\','/'):
                        continue
                    入口路径=os.path.normpath(os.path.abspath(文件url转路径(网址)))
                except Exception as 错误:
                    自身.所属上下文.日志.警告(错误)
                    continue
                if os.path.basename(入口路径)=='__init__.py':
                    包目录=os.path.dirname(入口路径)
                    命中=any(路径==入口路径 or 路径.startswith(包目录+os.sep) for 路径 in 接受路径)
                else:
                    命中=入口路径 in 接受路径
                if not 命中:
                    continue
                for 插件配置 in 自身.所属上下文.加载器.列出插件配置():
                    if 插件配置.选项.get('name')!=名称:
                        continue
                    父组=getattr(插件配置,'父组',None)
                    树=getattr(父组,'所属树',None) if 父组 is not None else None
                    这条基准=getattr(树.所属上下文,'基准网址',None) if 树 is not None else None
                    if 这条基准!=基准网址:
                        continue
                    纤程=插件配置.纤程
                    if 纤程 is None or 纤程.运行时 is None or 纤程.运行时.插件 is None:
                        continue
                    插件=纤程.运行时.插件
                    待重载插件表[插件]=重载记录(网址,纤程.运行时)
        return 待重载插件表

    def 替换一个插件(自身,旧插件:object,信息:重载记录,新插件:object):
        '拆掉旧插件，再用新插件重挂原纤程'
        try:
            相对=os.path.relpath(文件url转路径(信息.入口网址),自身.基准目录)
        except Exception:
            相对=信息.入口网址#相对路径失败时日志改用网址
        try:
            自身.所属上下文.注册表.删除(旧插件)
        except Exception as 错误:
            自身.所属上下文.日志.警告('拆除插件失败 %C',相对)
            自身.所属上下文.日志.警告(错误)
        try:
            自身.重挂纤程(新插件,信息.运行时)
            自身.所属上下文.日志.信息('已重载插件 %C',相对)
        except Exception as 错误:
            自身.所属上下文.日志.警告('重载插件失败 %C',相对)
            自身.所属上下文.日志.警告(错误)
            raise#交给部分重载回滚已换上的插件

    def 重挂纤程(自身,插件:object,运行时:纤程运行时):
        '用新插件在每条旧纤程的父上下文上重新启动'
        for 旧纤程 in list(运行时.纤程表):
            if getattr(旧纤程.父上下文.纤程,'编号',None) is None:#父已拆
                continue
            新纤程=旧纤程.父上下文.注册表.启动插件(插件,旧纤程.原始配置,自身.获取外层栈)
            新纤程.插件配置=旧纤程.插件配置
            if 新纤程.插件配置 is not None:
                新纤程.插件配置.纤程=新纤程
            新纤程.等待()

热更新.依赖=['加载器','定时器']#Cordis 依赖槽
default=热更新#Cordis 默认导出槽
