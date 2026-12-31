'一个会话的有效目录与耐久变更。有效目录是已提交记录，没有记录时用部署回退目录；原项目是会话头里的 cwd。给模型的当前目录上下文由 上下文.工作目录上下文 提供'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import os,threading#路径判定、同会话串行
lazy from collections.abc import Callable as 可调用
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator
lazy from ...基础设施.通用工具 import 紧凑json编码#模型可见路径的 JSON 引用
lazy from ...依赖.cordis import 服务
lazy from ...模型后端.llm import 消息工具#目录变更通知
lazy from ..会话投影 import 投影定义
lazy from ...文件系统.文件系统 import 解析选项
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话,会话事件

包名='@deepseek-ai/dsh-working-directory'
__all__=['工作目录插件','工作目录错误','工作目录配置']

class 工作目录错误(Exception):
    '工作目录拒绝的配置、空路径或不存在的目录'
    def __init__(自身,消息:str,请求路径:str|None=None):
        '请求路径只作属性，不进入消息文本'
        super().__init__(消息)
        自身.请求路径=请求路径

class 工作目录配置(BaseModel):
    '加载器配置。缺席的默认目录表示用启动目录，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    默认目录:str|None=Field(None,alias='defaultDirectory',description='没有已提交目录时用的绝对路径')

    @field_validator('默认目录')
    @classmethod
    def 核对默认目录(类,待验:str|None)->str|None:
        '给出时必须是绝对路径；相对路径会随进程启动目录漂移'
        if 待验 is None:
            return None
        if not os.path.isabs(待验):
            raise ValueError('defaultDirectory 必须是绝对路径')
        return 待验


class 工作目录工具:
    '围绕工作目录投影状态校验的操作'

    @staticmethod
    def 校验绝对目录(状态:str|None)->str|None:
        '投影只接受空值或非空绝对路径，拒绝值不写进消息'
        if 状态 is None:#尚未记录
            return None
        if isinstance(状态,str) and len(状态)>0 and os.path.isabs(状态):
            return 状态
        raise ValueError('工作目录投影必须是非空绝对路径或空值')

class 工作目录插件(服务):
    '一个会话的有效目录。变更写入会话日志，并通知下一步'
    依赖=['fs','sessionProjections']
    Config=工作目录配置

    def __init__(自身,上下文:上下文,配置值:工作目录配置):
        '登记投影，拆除时等在途操作结束'
        super().__init__(上下文,'workingDirectory')
        自身.默认目录=os.getcwd() if 配置值.默认目录 is None else 配置值.默认目录#无记录时的回退
        自身._会话锁表={}#会话 → 锁，强引用保存，禁用弱引用
        自身._表锁=threading.Lock()
        自身._条件=threading.Condition()#等在途操作
        自身._进行中=0
        自身._进行中线程=set()

        #投影只记已提交目录；头里没有 cwd 时状态为空
        def 生成初始目录(会话头:dict)->str|None:
            '会话头里没有 cwd 时投影为空，不把回退目录写进状态'
            if 'cwd' not in 会话头 or 会话头['cwd'] is None:
                return None
            return 会话头['cwd']

        def 折叠目录(状态:str|None,事件:会话事件)->str|None:
            '只有目录变更事件推进状态，其余事件保持原对象'
            if 事件.类型=='working-directory/change':
                return 事件.数据['cwd']
            return 状态

        def 生成视图目录(状态:str|None)->str|None:
            '主机状态即客户端视图'
            return 状态

        自身.ctx.sessionProjections.登记(投影定义(
            'workingDirectory',1,工作目录工具.校验绝对目录,生成初始目录,折叠目录,生成视图目录,工作目录工具.校验绝对目录,
        ))

        def 初态宿主(会话头:object,继承事件数:object)->dict|None:
            '还没有记录时不跟随任何执行宿主'
            return None

        def 应用宿主(状态:dict|None,事件:会话事件)->dict|None:
            '只由 workspace-root/change 里的 host 推进'
            if 事件.类型!='workspace-root/change':
                return 状态
            数据=事件.数据
            宿主=数据['host'] if 'host' in 数据 else None
            if 宿主 is None:
                return None
            return {'id':宿主['id'],'cwd':宿主['cwd']}

        def 校验宿主(状态:object)->dict|None:
            '空表示本机；否则必须是 id 与目录都在的对象'
            if 状态 is None:
                return None
            if not isinstance(状态,dict) or 'id' not in 状态 or 'cwd' not in 状态:
                raise TypeError('执行宿主状态必须是含 id 与 cwd 的对象')
            if not isinstance(状态['id'],str) or 状态['id']=='':
                raise ValueError('执行宿主的 id 必须是非空字符串')
            return 状态

        自身.ctx.sessionProjections.登记(投影定义(
            'workingDirectoryHost',1,校验宿主,初态宿主,应用宿主,校验宿主,None,
        ))

        #拆除时等其它线程离开；正在这次操作里的拆除线程不等自己
        def 创建寿命效果()->可调用:
            '拆除时等其他线程的在途操作结束'
            def 拆除服务():
                '本线程若正在操作里，不等自己，避免拆卸卡住'
                本线程=threading.get_ident()
                with 自身._条件:
                    while True:
                        他人=自身._进行中
                        if 本线程 in 自身._进行中线程:
                            他人-=1
                        if 他人<=0:
                            return
                        自身._条件.wait()
            return 拆除服务
        自身.ctx.副作用(创建寿命效果,'workingDirectory.lifetime')

    def 取当前目录(自身,会话:会话)->str:
        '不做文件系统访问。没有已提交记录时用部署回退目录'
        状态=自身.ctx.sessionProjections.状态(会话,'workingDirectory')
        if 状态 is None:
            return 自身.默认目录
        return 状态

    def 确保目录(自身,智能体:object)->str:
        '目录还在时返回已记录路径，不换成规范进程路径。消失时先提交回到原项目。投影仍为空时补记一条变更'
        def 执行确保()->str:
            '在串行临界区内确保'
            return 自身._确保目录(智能体)
        return 自身._串行执行(智能体,执行确保)

    def 切换目录(自身,智能体:object,路径:str)->str:
        '返回前提交规范绝对路径。相对路径按当前目录解析。已有进程各自保留自己的目录'
        def 执行切换()->str:
            '在串行临界区内切换'
            return 自身._切换目录(智能体,路径)
        return 自身._串行执行(智能体,执行切换)

    def 宿主(自身,会话:会话)->dict|None:
        '读会话最近一次记录的执行宿主与目录。没有记录则是 None'
        状态=自身.ctx.sessionProjections.状态(会话,'workingDirectoryHost')
        return None if 状态 is None else {'id':状态['id'],'cwd':状态['cwd']}

    def 设宿主(自身,会话:会话,目录:str|None,宿主:dict|None):
        '记录一次宿主选择。选本机时只写目录'
        载荷={'cwd':目录}
        if 宿主 is not None:
            载荷['host']={'id':宿主['id'],'cwd':宿主['cwd']}
        会话.追加('workspace-root/change',载荷)

    def _确保目录(自身,智能体:object)->str:
        '目录还在则可能补记；否则提交恢复后的原项目'
        当前=自身.取当前目录(智能体.session)
        目标=自身.ctx.fs.解析(当前,解析选项())
        信息=自身.ctx.fs.状态(目标)
        智能体.ctx.纤程.断言活动()#智能体纤程仍在
        if 信息 is not None and 信息.类型=='directory':
            if 自身.ctx.sessionProjections.状态(智能体.session,'workingDirectory') is None:#还没提交过
                智能体.session.追加('working-directory/change',{'cwd':当前})
            return 当前
        会话头=智能体.session.header
        if 'cwd' not in 会话头 or 会话头['cwd'] is None:#头没有原项目
            原始目录=自身.默认目录
        else:
            原始目录=会话头['cwd']
        恢复目录=自身._要求目录(原始目录,原始目录)#原项目必须存在
        自身._提交目录变更(智能体,恢复目录,True)
        return 恢复目录

    def _切换目录(自身,智能体:object,路径:str)->str:
        '空 cd 拒绝；其余交给目录存在性检查'
        if len(路径)==0:
            raise 工作目录错误('工作目录：cd 不能为空')
        目录=自身._要求目录(路径,自身.取当前目录(智能体.session))#相对当前目录
        自身._提交目录变更(智能体,目录,False)
        return 目录

    def _要求目录(自身,路径:str,当前目录:str)->str:
        '解析后必须是已存在的目录，返回执行世界的规范路径'
        目标=自身.ctx.fs.解析(路径,解析选项(当前目录))
        信息=自身.ctx.fs.状态(目标)
        if 信息 is None or 信息.类型!='directory':
            raise 工作目录错误('工作目录：目录不存在',路径)#不把路径写入消息
        return 自身.ctx.fs.进程路径(目标)

    def _提交目录变更(自身,智能体:object,目录:str,已恢复:bool):
        '目录没变则不写事件。通知入队失败只警告，不回滚已追加的变更'
        智能体.ctx.纤程.断言活动()#智能体纤程仍在
        先前=自身.取当前目录(智能体.session)#提交前的有效目录
        if 先前==目录:
            return
        智能体.session.追加('working-directory/change',{'cwd':目录})
        先前引=紧凑json编码(先前)#模型可见引用
        目录引=紧凑json编码(目录)
        if 已恢复:#原目录不可用
            文本=f'工作目录 {先前引} 不可用。当前工作目录是 {目录引}。'
        else:
            文本=f'工作目录已从 {先前引} 改为 {目录引}。'
        通知=消息工具.创建用户消息({
            'content':[{'type':'text','text':文本}],
            'source':{'kind':'working-directory'},
        })
        try:
            智能体.注入(通知)#下一步注入，不唤醒
        except Exception as 错误:#注入的失败类型不固定
            自身.ctx.日志.警告(f'工作目录已提交，但无法排队其通知：{type(错误).__name__}: {错误}')

    def _串行执行(自身,智能体:object,动作:可调用)->str:
        '同一会话的目录操作不交错。锁不可重入。在途计数在拿到锁之后才加，避免拆除线程持锁等待尚未进临界区的排队者'
        锁=自身._获取会话锁(智能体.session)
        线程=threading.get_ident()
        已计入=False
        with 锁:
            with 自身._条件:
                自身._进行中+=1
                自身._进行中线程.add(线程)
                已计入=True#销账只针对已计入的
            try:
                智能体.ctx.纤程.断言活动()#智能体纤程仍在
                return 动作()
            finally:#先销账再释放会话锁
                if 已计入:
                    with 自身._条件:
                        自身._进行中-=1
                        自身._进行中线程.discard(线程)
                        自身._条件.notify_all()#拆除侧重查

    def _获取会话锁(自身,会话:会话)->threading.Lock:
        '每个会话一把锁，会话回收后锁一并消失'
        with 自身._表锁:#建锁互斥
            if 会话 in 自身._会话锁表:
                return 自身._会话锁表[会话]
            会话锁=threading.Lock()
            自身._会话锁表[会话]=会话锁
            return 会话锁

default=工作目录插件
