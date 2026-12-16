'命令解释器执行器：补全规格、拉起子进程、旁路盯退出'
import math
import os
import threading
from dataclasses import replace as 替换
from ...工具.线程调度 import 排期
from ...依赖.cordis import 服务
from ...工具.超时 import 夹取超时
from ...配置.配置 import 安装设置段
from .渲染 import 一路输出
from .规格 import (
    命令解释器设置命名空间,收集流,到期分类,溢出配置,收集模式,三路输入输出,启动规格,执行规格,进程结果,
)

__all__=[
    '命令解释器执行器','本地执行器','后台进程句柄',
    '断言正有限数','空读取器','获取收集流','读取最终输出','装饰句柄结果',
]

class 命令解释器执行器(服务):
    '一个上下文一份外壳实现。执行交出句柄：等待结果是前台，留下句柄是后台'
    def __init__(自身,上下文):
        '登记为 shell'
        super().__init__(上下文,'shell')

    @property
    def 沙箱模式(自身):
        '不沙箱时为空'
        return None

    def 解析(自身,请求):
        '把请求补成规格'
        raise NotImplementedError('命令解释器执行器.解析')

    def 执行(自身,规格):
        '按规格派生命令，返回活句柄'
        raise NotImplementedError('命令解释器执行器.执行')

def 断言正有限数(错误类型,前缀,名称,值):
    '配置和请求里的时长、字节数必须是正的有限数。布尔先排除'
    if isinstance(值,bool) or not isinstance(值,(int,float)) or not math.isfinite(值) or 值<=0:
        raise 错误类型(f'{前缀}：{名称} 必须是正的有限数')

def 读取最终输出(读取器):
    '从偏移 0 读出结算后的一路收集。子进程一次读取在这里收成一路输出'
    读出=读取器.自偏移读取(0)
    溢出=读出['spillPath'] if 'spillPath' in 读出 else None
    return 一路输出(读出['text'],读出['lossy'],溢出)

class 空读取器:
    '派生失败时两路收集都是空的'
    def 自偏移读取(自身,起始字节):
        '始终空'
        return {'text':'','lossy':False,'nextOffset':起始字节}

def 获取收集流(句柄,错误类型):
    '启动规格要求的 stdout 和 stderr 必须都在'
    已收集=句柄.collected
    标准输出=已收集['stdout'] if 'stdout' in 已收集 else None
    标准误=已收集['stderr'] if 'stderr' in 已收集 else None
    if 标准输出 is None or 标准误 is None:
        raise 错误类型('子进程实现丢掉了请求的收集流')
    return 收集流(标准输出,标准误)

class 后台进程句柄:
    '一次派生的句柄。结果() 只在基础设施失败时抛出'
    def __init__(自身,运行中,收集,规格,宿主,分类函数):
        '记下子进程、两路收集和到期分类'
        自身.status='running'
        自身.exitCode=None
        自身.signal=None
        自身.done=threading.Event()#置位表示结算已写下
        自身.完成事实=[None]#只写一次；失败放异常
        自身.sandbox=None
        自身.运行中=运行中
        自身.收集=收集
        自身.规格=规格
        自身.执行器=宿主
        自身.失败说明=None
        自身.标准输出偏移=0
        自身.标准误偏移=0
        自身.投影=None
        自身.交出=None
        自身.提供方失败=None
        自身.分类函数=分类函数
        自身.已取消=False

    def 结果(自身):
        '阻塞到进程结束。同一进程复用同一次投影，交出原键'
        if 自身.交出 is not None:
            return 自身.交出
        自身.交出=自身.取结局().成字典()
        return 自身.交出

    def 取结局(自身):
        '进程结果。失败把异常放进投影再抛出'
        if isinstance(自身.投影,BaseException):
            raise 自身.投影
        if 自身.投影 is not None:
            return 自身.投影
        #结算失败或提供方失败都写成投影再抛出
        自身.done.wait()
        事实=自身.完成事实[0]
        if isinstance(事实,BaseException):
            自身.投影=事实
            raise 事实
        if 自身.提供方失败 is not None:
            if isinstance(自身.提供方失败,BaseException):
                自身.投影=自身.提供方失败
            else:
                自身.投影=自身.执行器.错误类型(str(自身.提供方失败))
            raise 自身.投影
        #正常结局组装一次后缓存
        分类=自身.分类函数()
        自身.投影=进程结果(
            自身.exitCode,
            自身.signal,
            分类.已超时,
            分类.已中止,
            自身.规格.超时毫秒,
            读取最终输出(自身.收集.标准输出),
            读取最终输出(自身.收集.标准误),
        )
        return 自身.投影

    def 消费启动失败(自身):
        '失败说明只交付一次'
        说明='' if 自身.失败说明 is None else 自身.失败说明
        自身.失败说明=None
        return 说明

    def 读取输出(自身):
        '读出自上次以来的输出。标准错误整段放在 [stderr] 后面'
        #从各自上次偏移读，并把偏移推到 nextOffset
        标准输出读取=自身.收集.标准输出.自偏移读取(自身.标准输出偏移)
        标准误读取=自身.收集.标准误.自偏移读取(自身.标准误偏移)
        自身.标准输出偏移=标准输出读取['nextOffset']
        自身.标准误偏移=标准误读取['nextOffset']
        #启动失败说明接在这段标准错误末尾
        启动失败=自身.消费启动失败()
        if len(标准误读取['text'])>0 and not 标准误读取['text'].endswith('\n'):
            失败分隔='\n'
        else:
            失败分隔=''
        标准误文本=标准误读取['text']
        if len(启动失败)>0:
            标准误文本=标准误文本+失败分隔+启动失败
        标准输出文本=标准输出读取['text']
        if len(标准输出文本)>0 and not 标准输出文本.endswith('\n'):
            分隔='\n'
        else:
            分隔=''
        if len(标准误文本)>0:
            增量=标准输出文本+分隔+'[stderr]\n'+标准误文本
        else:
            增量=标准输出文本
        #溢出路径随这次增量一起交回
        读取={'delta':增量,'lossy':标准输出读取['lossy'] is True or 标准误读取['lossy'] is True}
        if 'spillPath' in 标准输出读取:
            读取['stdoutSpillPath']=标准输出读取['spillPath']
        if 'spillPath' in 标准误读取:
            读取['stderrSpillPath']=标准误读取['spillPath']
        return 读取

    def 杀死进程(自身):
        '终止底层进程树。已结束返回 False；幂等'
        if 自身.status!='running' or 自身.done.is_set():
            return False
        自身.已取消=True
        运行中=自身.运行中
        if 运行中 is None:
            return False
        杀死=getattr(运行中,'杀死',None)
        if 杀死 is None:
            return False
        return bool(杀死())

    def 记下启动失败(自身,错误):
        '提供方失败留在句柄上，前缀后的说明会给模型看'
        细节='无法打印的提供方失败'
        try:
            细节=str(错误)
        except Exception:
            pass#__str__ 再抛时留下固定诊断
        自身.失败说明=自身.执行器.启动失败前缀+细节
        自身.提供方失败=错误

    def 盯退出(自身,拆除截止=None):
        '旁路等到子进程结束，再写回本句柄。句柄的 done 不拒绝'
        def 收尾():
            if 拆除截止 is not None:
                拆除截止()

        def 启动拒绝(错误):
            自身.status='killed'
            自身.记下启动失败(错误)
            自身.执行器.通知进程结束(自身,自身.失败说明,True,错误)
            自身.完成事实[0]=None
            自身.done.set()
            收尾()

        def 写下退出结算(结算):
            try:
                #有信号或被取消记成 killed，否则 completed
                if 自身.status=='running':
                    if 结算['signal'] is not None or 自身.已取消:
                        自身.status='killed'
                    else:
                        自身.status='completed'
                自身.exitCode=结算['exitCode']
                自身.signal=结算['signal']
                错快照=自身.收集.标准误.自偏移读取(0)
                自身.执行器.通知进程结束(自身,错快照['text'],False)
                自身.完成事实[0]=None
                自身.done.set()
            except Exception as 处理错误:
                启动拒绝(处理错误)
                return
            收尾()

        def 监视退出():
            try:
                自身.运行中.done.wait()#等子进程自己的 done
                结算=自身.运行中.退出事实[0]
            except Exception as 错误:
                启动拒绝(错误)
                return
            写下退出结算(结算)

        threading.Thread(target=监视退出,daemon=True).start()

class 本地执行器(命令解释器执行器):
    '本地外壳共用的配置、规格、环境和截止。子类只提供 argv'
    依赖=['subprocess']
    错误类型=Exception
    启动失败前缀='子进程在报告结局之前失败：'
    超时原因='BASH_TIMEOUT'
    环境覆盖={}
    超时标签='request.timeoutMs'
    配置前缀='本地外壳'
    认到期政策=True

    def __init__(自身,上下文,配置,校验配置,变更时):
        '入口配置先校验，再交给设置段'
        super().__init__(上下文)
        校验配置(配置)

        def 读取入口配置():
            return 配置

        自身.配置源=读取入口配置

        def 设置配置源(当前):
            自身.配置源=当前

        安装设置段(上下文,命令解释器设置命名空间,type(自身).Config,配置,{
            'validate':校验配置,
            'setSource':设置配置源,
            'onChange':变更时,
        })

    @property
    def 配置(自身):
        '当前权威配置'
        return 自身.配置源()

    def 解析(自身,请求):
        '补工作目录和超时。到期政策只有认的执行器才写入规格'
        #超时先夹取，标准输出上限缺省用配置
        当前=自身.配置
        超时毫秒=夹取超时(
            请求['timeoutMs'] if 'timeoutMs' in 请求 else None,
            当前['timeoutMs'],
            当前['maxTimeoutMs'],
            自身.超时标签,
        )
        标准输出上限=请求['stdoutMaxBytes'] if 'stdoutMaxBytes' in 请求 else None
        if 标准输出上限 is None:
            标准输出上限=当前['maxOutputBytes']
        断言正有限数(自身.错误类型,自身.配置前缀,'request.stdoutMaxBytes',标准输出上限)
        #工作目录按请求、配置、进程当前目录取值
        工作目录=请求['workdir'] if 'workdir' in 请求 else None
        if 工作目录 is None:
            工作目录=当前['cwd'] if 'cwd' in 当前 else None
        if 工作目录 is None:
            工作目录=os.getcwd()
        #请求是别的包交来的原键；认到期时才写入到期，否则留空
        if 自身.认到期政策:
            到期=请求['onExpiry'] if 'onExpiry' in 请求 and 请求['onExpiry'] is not None else 'kill'
        else:
            到期=None
        标准输入=请求['stdin'] if 'stdin' in 请求 and 请求['stdin'] is not None else None
        环境=请求['env'] if 'env' in 请求 and 请求['env'] is not None else None
        托管环境=请求['dshEnv'] if 'dshEnv' in 请求 and 请求['dshEnv'] is not None else None
        return 执行规格(
            请求['command'],
            工作目录,
            超时毫秒,
            标准输出上限,
            请求['sandboxPolicy'] if 'sandboxPolicy' in 请求 else None,
            到期,
            标准输入,
            环境,
            托管环境,
        )

    def 拉起规格(自身,规格,标准输出上限,参数表):
        '把 argv 和预算收成子进程启动规格'
        当前=自身.配置
        溢出=溢出配置(当前['maxSpillBytes'])
        #有标准输入就作为 data 送入，否则忽略。data 是子进程认的键
        if 规格.标准输入 is not None:
            输入处置={'data':规格.标准输入}
        else:
            输入处置='ignore'
        #环境覆盖打底，请求里的 env 与 dshEnv 再盖上去
        调用环境=dict(自身.环境覆盖)
        if 规格.环境 is not None:
            调用环境.update(规格.环境)
        if 规格.托管环境 is not None:
            调用环境.update(规格.托管环境)
        return 启动规格(
            list(参数表),
            规格.工作目录,
            三路输入输出(
                输入处置,
                收集模式(标准输出上限,溢出),
                收集模式(当前['maxOutputBytes'],溢出),
            ),
            当前['graceMs'],
            调用环境,
        )

    def 按参数表执行(自身,规格,参数表或准备,拉起后通知=None):
        '跑一条 argv。准备函数可以改 argv，到期为 none 时不设截止'
        #认到期政策时才读到期，否则一律 kill
        if 自身.认到期政策:
            到期=规格.到期 if 规格.到期 is not None else 'kill'
        else:
            到期='kill'
        已超时=False
        取消定时=None
        已拆=False
        #到期为 kill 才记超时，收尾时取消定时器
        if 到期=='kill':
            def 标记已超时():
                '到期只记超时，进程继续跑到自己结束'
                nonlocal 已超时
                已超时=True

            def 判断到期分类():
                return 到期分类(已超时,False)

            def 拆除截止():
                nonlocal 已拆
                已拆=True
                取消=取消定时
                if 取消 is not None:
                    取消()
        else:
            def 判断到期分类():
                return 到期分类(False,False)

            def 拆除截止():
                return
        #准备函数抛错时也要拆掉截止
        if callable(参数表或准备):
            try:
                参数表或准备=参数表或准备()
            except BaseException as 错误:
                拆除截止()
                raise 错误
        if 到期=='kill' and not 已拆:
            取消定时=排期(规格.超时毫秒,标记已超时)
        运行中=None
        同步错误=None
        try:
            启动字典=自身.拉起规格(规格,规格.标准输出上限,参数表或准备).成字典()
            运行中=自身.ctx.subprocess.启动(启动字典)
        except BaseException as 错误:
            同步错误=错误
        if 运行中 is not None:
            收集=获取收集流(运行中,自身.错误类型)
        else:
            空白读取=空读取器()
            收集=收集流(空白读取,空白读取)
        进程=后台进程句柄(运行中,收集,规格,自身,判断到期分类)
        #同步启动失败不监视退出，句柄直接结算
        if 同步错误 is not None:
            进程.status='killed'
            进程.记下启动失败(同步错误)
            进程.执行器.通知进程结束(进程,进程.失败说明,True,同步错误)
            进程.完成事实[0]=None
            进程.done.set()
            拆除截止()
        else:
            进程.盯退出(拆除截止)
        if 拉起后通知 is not None:
            拉起后通知(进程)
        return 进程

    def 通知进程结束(自身,进程,标准误,启动失败,启动错误=None):
        '子类在这里盖执行事实'
        return

def 装饰句柄结果(句柄,映射,映射错误=None):
    '成功和失败都只映射一次，之后按原键再交'
    原结果=句柄.取结局
    盒子={}

    def 读取映射结果():
        #原结果只调用一次，错误可被映射错误改写
        if '值' in 盒子:
            return 盒子['值']
        if '错误' in 盒子:
            raise 盒子['错误']
        try:
            值=映射(原结果()).成字典()
            盒子['值']=值
            return 盒子['值']
        except Exception as 错误:
            if 映射错误 is None:
                盒子['错误']=错误
                raise
            try:
                映射错误(错误)
            except Exception as 改写后错误:
                盒子['错误']=改写后错误
                raise
            盒子['错误']=错误
            raise

    句柄.结果=读取映射结果
    return 句柄
