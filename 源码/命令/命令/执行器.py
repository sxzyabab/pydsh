'命令解释器执行器：补全规格、拉起子进程、旁路盯退出'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy import math
lazy import os
lazy import threading
lazy from dataclasses import replace as 替换
lazy from ...工具.线程调度 import 线程调度器
lazy from ...依赖.cordis import 服务
lazy from ...工具.超时 import 超时取值工具
lazy from ...配置.配置 import 设置段工具,设置段钩子
lazy from ...模型后端.llm import 异常工具
lazy from .渲染 import 一路输出
lazy from ...子进程.子进程 import (
    溢出配置,收集模式,三路输入输出,启动规格,标准输入批,进程环境,一次读取,
)
lazy from .规格 import (
    命令解释器设置命名空间,收集流,到期分类,命令请求,执行规格,进程结果,
)
lazy from .外壳配置 import 外壳配置
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...子进程.子进程 import 句柄

__all__=[
    '命令解释器执行器','本地执行器','后台进程句柄','外壳配置',
    '断言正有限数','空读取器','执行器工具',
]

class 命令解释器执行器(服务):
    '一个上下文一份外壳实现。执行交出句柄：等待结果是前台，留下句柄是后台'
    def __init__(自身,上下文:上下文):
        '登记为 shell'
        super().__init__(上下文,'shell')

    @property
    def 沙箱模式(自身)->str|None:
        '不沙箱时为空'
        return None

    def 解析(自身,请求:命令请求)->执行规格:
        '把请求补成规格'
        raise NotImplementedError('命令解释器执行器.解析')

    def 执行(自身,规格:执行规格)->后台进程句柄:
        '按规格派生命令，返回活句柄'
        raise NotImplementedError('命令解释器执行器.执行')

def 断言正有限数(错误类型:type,前缀:str,名称:str,值:object):
    '配置和请求里的时长、字节数必须是正的有限数。布尔先排除'
    if isinstance(值,bool) or not isinstance(值,(int,float)) or not math.isfinite(值) or 值<=0:
        raise 错误类型(f'{前缀}：{名称} 必须是正的有限数')

class 执行器工具:
    '命令执行器共用的收集流读取、失败阶段标记与句柄结果装饰'

    @staticmethod
    def 读取最终输出(读取器:object)->一路输出:
        '从偏移 0 读出结算后的一路收集。子进程一次读取在这里收成一路输出'
        读出=读取器.自偏移读取(0)
        return 一路输出(读出.文本,读出.有损,读出.溢出路径)

    @staticmethod
    def 获取收集流(句柄:句柄,错误类型:type)->收集流:
        '启动规格要求的 stdout 和 stderr 必须都在'
        已收集=句柄.收集
        标准输出=None if 已收集 is None else 已收集.标准输出
        标准误=None if 已收集 is None else 已收集.标准错误
        if 标准输出 is None or 标准误 is None:
            raise 错误类型('子进程实现丢掉了请求的收集流')
        return 收集流(标准输出,标准误)

    @staticmethod
    def 标记失败阶段(错误:BaseException,阶段:str):
        '把失败发生在哪一步记到异常上，工具结果与日志会带出这个阶段；已有阶段不覆盖'
        if getattr(错误,'失败阶段',None) is not None:
            return
        try:
            错误.失败阶段=阶段
        except AttributeError:#带 __slots__ 的异常挂不上标记，诊断少一段但不改动原错误
            return

    @staticmethod
    def 装饰句柄结果(句柄:后台进程句柄,映射:可调用,映射错误:可调用|None=None)->后台进程句柄:
        '成功和失败都只映射一次，之后按原键再交'
        原结果=句柄.取结局
        盒子={}

        def 读取映射结果()->object:
            #原结果只调用一次，错误可被映射错误改写
            if '值' in 盒子:
                return 盒子['值']
            if '错误' in 盒子:
                raise 盒子['错误']
            try:
                值=映射(原结果())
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

class 空读取器:
    '派生失败时两路收集都是空的'
    def 自偏移读取(自身,起始字节:int)->一次读取:
        '始终空'
        return 一次读取('',起始字节,False)

class 后台进程句柄:
    '一次派生的句柄。结果() 只在基础设施失败时抛出'
    def __init__(自身,运行中:句柄|None,收集:收集流,规格:执行规格,宿主:本地执行器,分类函数:可调用):
        '记下子进程、两路收集和到期分类'
        自身.状态='running'
        自身.退出码=None
        自身.信号=None
        自身.完成=threading.Event()#置位表示结算已写下
        自身.完成事实=None#只写一次；失败放异常
        自身.沙箱=None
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

    def 结果(自身)->进程结果:
        '阻塞到进程结束。同一进程复用同一次投影，交出原键'
        if 自身.交出 is not None:
            return 自身.交出
        自身.交出=自身.取结局()
        return 自身.交出

    def 取结局(自身)->进程结果:
        '进程结果。失败把异常放进投影再抛出'
        if isinstance(自身.投影,BaseException):
            raise 自身.投影
        if 自身.投影 is not None:
            return 自身.投影
        #结算失败或提供方失败都写成投影再抛出
        自身.完成.wait()
        事实=自身.完成事实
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
            自身.退出码,
            自身.信号,
            分类.已超时,
            分类.已中止,
            自身.规格.超时毫秒,
            执行器工具.读取最终输出(自身.收集.标准输出),
            执行器工具.读取最终输出(自身.收集.标准误),
        )
        return 自身.投影

    def 消费启动失败(自身)->str:
        '失败说明只交付一次'
        说明='' if 自身.失败说明 is None else 自身.失败说明
        自身.失败说明=None
        return 说明

    def 读取输出(自身)->dict:
        '读出自上次以来的输出。标准错误整段放在 [stderr] 后面'
        #从各自上次偏移读，并把偏移推到 nextOffset
        标准输出读取=自身.收集.标准输出.自偏移读取(自身.标准输出偏移)
        标准误读取=自身.收集.标准误.自偏移读取(自身.标准误偏移)
        自身.标准输出偏移=标准输出读取.下一偏移
        自身.标准误偏移=标准误读取.下一偏移
        #启动失败说明接在这段标准错误末尾
        启动失败=自身.消费启动失败()
        if len(标准误读取.文本)>0 and not 标准误读取.文本.endswith('\n'):
            失败分隔='\n'
        else:
            失败分隔=''
        标准误文本=标准误读取.文本
        if len(启动失败)>0:
            标准误文本=标准误文本+失败分隔+启动失败
        标准输出文本=标准输出读取.文本
        if len(标准输出文本)>0 and not 标准输出文本.endswith('\n'):
            分隔='\n'
        else:
            分隔=''
        if len(标准误文本)>0:
            增量=标准输出文本+分隔+'[stderr]\n'+标准误文本
        else:
            增量=标准输出文本
        #溢出路径随这次增量一起交回
        读取={'delta':增量,'lossy':标准输出读取.有损 is True or 标准误读取.有损 is True}
        if 标准输出读取.溢出路径 is not None:
            读取['stdoutSpillPath']=标准输出读取.溢出路径
        if 标准误读取.溢出路径 is not None:
            读取['stderrSpillPath']=标准误读取.溢出路径
        return 读取

    def 杀死进程(自身)->bool:
        '终止底层进程树。已结束返回 False；幂等'
        if 自身.状态!='running' or 自身.完成.is_set():
            return False
        自身.已取消=True
        运行中=自身.运行中
        if 运行中 is None:
            return False
        return bool(运行中.杀死())

    def 记下启动失败(自身,错误:object):
        '提供方失败留在句柄上，前缀后的说明会给模型看'
        自身.失败说明=自身.执行器.启动失败前缀+异常工具.失败摘要(错误)
        自身.提供方失败=错误

    def 盯退出(自身,拆除截止:可调用|None=None):
        '旁路等到子进程结束，再写回本句柄。句柄的 done 不拒绝'
        def 收尾():
            if 拆除截止 is not None:
                拆除截止()

        def 启动拒绝(错误:object):
            自身.状态='killed'
            自身.记下启动失败(错误)
            自身.执行器.通知进程结束(自身,自身.失败说明,True,错误)
            自身.完成事实=None
            自身.完成.set()
            收尾()

        def 写下退出结算(结算:object):
            try:
                #有信号或被取消记成 killed，否则 completed
                if 自身.状态=='running':
                    if 结算.信号 is not None or 自身.已取消:
                        自身.状态='killed'
                    else:
                        自身.状态='completed'
                自身.退出码=结算.退出码
                自身.信号=结算.信号
                错快照=自身.收集.标准误.自偏移读取(0)
                自身.执行器.通知进程结束(自身,错快照.文本,False)
                自身.完成事实=None
                自身.完成.set()
            except Exception as 处理错误:
                启动拒绝(处理错误)
                return
            收尾()

        def 监视退出():
            try:
                自身.运行中.完成.wait()#等子进程自己的完成
                结算=自身.运行中.退出事实[0]
            except Exception as 错误:
                启动拒绝(错误)
                return
            if isinstance(结算,BaseException):#受管范围没能结算出退出事实：起始失败或基础设施失败
                启动拒绝(结算)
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

    def __init__(自身,上下文:上下文,配置:外壳配置,变更时:可调用):
        '入口配置已由加载器校验成模型，再交给设置段'
        super().__init__(上下文)
        if not isinstance(配置,外壳配置):
            配置=type(自身).Config.model_validate(配置)

        def 读取入口配置()->外壳配置:
            return 配置

        自身.配置源=读取入口配置

        def 设置配置源(当前:可调用):
            自身.配置源=当前

        设置段工具.安装设置段(上下文,命令解释器设置命名空间,type(自身).Config,配置,设置段钩子(设置配置源,变更时))

    @property
    def 配置(自身)->外壳配置:
        '当前权威配置'
        return 自身.配置源()

    def 解析(自身,请求:命令请求)->执行规格:
        '补工作目录和超时。到期政策只有认的执行器才写入规格'
        #超时先夹取，标准输出上限缺省用配置
        当前=自身.配置
        超时毫秒=超时取值工具.夹取超时(
            请求.超时毫秒,
            当前.超时毫秒,
            当前.最大超时毫秒,
            自身.超时标签,
        )
        标准输出上限=请求.标准输出上限
        if 标准输出上限 is None:
            标准输出上限=当前.最大输出字节
        断言正有限数(自身.错误类型,自身.配置前缀,'request.stdoutMaxBytes',标准输出上限)
        #工作目录按请求、配置、进程当前目录取值
        工作目录=请求.工作目录
        if 工作目录 is None:
            工作目录=当前.工作目录
        if 工作目录 is None:
            工作目录=os.getcwd()
        #认到期时才写入到期，否则留空
        if 自身.认到期政策:
            到期=请求.到期 if 请求.到期 is not None else 'kill'
        else:
            到期=None
        标准输入=请求.标准输入
        环境=请求.环境
        托管环境=请求.托管环境
        return 执行规格(
            请求.命令,
            工作目录,
            超时毫秒,
            标准输出上限,
            请求.沙箱政策,
            到期,
            标准输入,
            环境,
            托管环境,
        )

    def 拉起规格(自身,规格:执行规格,标准输出上限:object,参数表:list)->启动规格:
        '把 argv 和预算收成子进程启动规格'
        当前=自身.配置
        溢出=溢出配置(当前.最大溢出字节)
        #有标准输入就一次写完即关，否则忽略
        if 规格.标准输入 is not None:
            输入处置=标准输入批(规格.标准输入)
        else:
            输入处置='ignore'
        #环境覆盖打底，请求里的 env 与 dshEnv 再盖上去
        调用环境=dict(自身.环境覆盖)
        if 规格.环境 is not None:
            调用环境.update(规格.环境)
        if 规格.托管环境 is not None:
            调用环境.update(规格.托管环境)
        return 启动规格(
            tuple(参数表),
            规格.工作目录,
            三路输入输出(
                输入处置,
                收集模式(标准输出上限,溢出),
                收集模式(当前.最大输出字节,溢出),
            ),
            当前.宽限毫秒,
            进程环境.从原始(调用环境),
        )

    def 按参数表执行(自身,规格:执行规格,参数表或准备:object,拉起后通知:可调用|None=None)->后台进程句柄:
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

            def 判断到期分类()->到期分类:
                return 到期分类(已超时,False)

            def 拆除截止():
                nonlocal 已拆
                已拆=True
                取消=取消定时
                if 取消 is not None:
                    取消()
        else:
            def 判断到期分类()->到期分类:
                return 到期分类(False,False)

            def 拆除截止():
                return
        #准备函数抛错时也要拆掉截止
        if callable(参数表或准备):
            try:
                参数表或准备=参数表或准备()
            except BaseException as 错误:
                拆除截止()
                执行器工具.标记失败阶段(错误,'准备启动参数')
                自身.ctx.日志.警告('命令执行器：准备启动参数失败',错误)
                raise
        if 到期=='kill' and not 已拆:
            取消定时=线程调度器.排期(规格.超时毫秒,标记已超时)
        运行中=None
        同步错误=None
        try:
            运行中=自身.ctx.subprocess.启动(自身.拉起规格(规格,规格.标准输出上限,参数表或准备))
        except BaseException as 错误:
            执行器工具.标记失败阶段(错误,'拉起子进程')
            自身.ctx.日志.警告('命令执行器：拉起子进程失败',错误)
            同步错误=错误
        if 运行中 is not None:
            收集=执行器工具.获取收集流(运行中,自身.错误类型)
        else:
            空白读取=空读取器()
            收集=收集流(空白读取,空白读取)
        进程=后台进程句柄(运行中,收集,规格,自身,判断到期分类)
        #同步启动失败不监视退出，句柄直接结算
        if 同步错误 is not None:
            进程.状态='killed'
            进程.记下启动失败(同步错误)
            进程.执行器.通知进程结束(进程,进程.失败说明,True,同步错误)
            进程.完成事实=None
            进程.完成.set()
            拆除截止()
        else:
            进程.盯退出(拆除截止)
        if 拉起后通知 is not None:
            拉起后通知(进程)
        return 进程

    def 通知进程结束(自身,进程:后台进程句柄,标准误:str,启动失败:bool,启动错误:object=None):
        '子类在这里盖执行事实'
        return

