'会话寻址、冷可读技能名录'
from ....依赖.cordis import 服务
from ..请求面.远程错误与并发 import 远程错误消息
from ....会话检索.会话查询 import 会话不存在
from ..异常 import 远程错误

__all__=['会话技能名录']

class 会话技能名录(服务):
    '在不激活冷智能体的情况下列出技能'
    依赖=['agents','sessionQuery','workingDirectory']

    def __init__(自身,上下文):
        '登记 sessionSkillCatalog 服务'
        super().__init__(上下文,'sessionSkillCatalog')

    def list(自身,请求,信号):
        '列出会话可见的用户可调用技能。请求为 dict'
        会话标识=请求['sessionId']
        工作目录=None
        预设=None
        try:
            #读投影里的目录和预设，观测用完就关闭
            观测=自身.ctx.sessionQuery.observeSession(会话标识)
            try:
                if 观测.projections is None:
                    raise 远程错误('gateway/internal','skill catalog requires a projected Session observation',{})
                值=观测.projections['values']
                头=观测.header
                投影目录=值.get('workingDirectory') if isinstance(值,dict) else None
                头目录=头.get('cwd') if isinstance(头,dict) else None
                工作目录=投影目录 if 投影目录 is not None else 头目录
                预设=值.get('agentPreset') if isinstance(值,dict) else None
            finally:
                if hasattr(观测,'close'):
                    观测.close()
        except 远程错误:
            raise#原样
        except 会话不存在:
            raise 远程错误('session/not-found','session "'+str(会话标识)+'" not found',{'sessionId':会话标识})
        except BaseException as 错误:
            raise 远程错误('gateway/internal','无法检查会话 "'+str(会话标识)+'"：'+远程错误消息(错误),{})
        活跃=自身.ctx.agents.获取(会话标识)
        #活会话确保目录。冷会话没有目录时用默认目录
        if 活跃 is not None:
            工作目录=自身.ctx.workingDirectory.ensure(活跃,None)
        elif 工作目录 is None:
            工作目录=自身.ctx.workingDirectory.默认目录
        #预设作用域的 skills，没有则用全局注册表
        预设服务=自身.ctx.获取服务('agentPresets')
        作用域注册表=预设服务.serviceFor(活跃,'skills') if (活跃 is not None and 预设服务 is not None) else None
        技能注册表=作用域注册表 if 作用域注册表 is not None else 自身.ctx.获取服务('skills')
        if 技能注册表 is None:
            raise 远程错误('gateway/internal','技能注册表不存在：此会话的智能体预设和宿主组合都没有挂载 @deepseek-ai/dsh-skill',{})
        租约=None if 活跃 is not None else 自身._作用域(预设)
        作用域=活跃 if 活跃 is not None else (None if 租约 is None else 租约.get('key'))
        try:
            #只投影可给用户调用的技能
            from ....技能.技能 import 查找选项
            列表=技能注册表.列出(查找选项(工作目录,作用域))
            技能列表=[技能 for 技能 in 列表 if 技能.可给用户()]
            投影=[]
            for 技能 in 技能列表:
                条目={'name':技能.技能名,'description':技能.描述,'modelInvocable':技能.调用.模型可调用}
                if 技能.路径 is not None:
                    条目['path']=技能.路径
                if 技能.何时使用 is not None:
                    条目['whenToUse']=技能.何时使用
                投影.append(条目)
            return {'skills':投影}
        except 远程错误:
            raise#原样
        except (OSError,ValueError,TypeError,KeyError,AttributeError) as 错误:
            raise 远程错误('gateway/internal','技能列表失败：'+远程错误消息(错误),{})
        finally:#放掉冷租约
            if 租约 is not None:
                租约.拆除()

    def _作用域(自身,智能体预设):
        '解析站立预设作用域，不创建智能体'
        预设服务=自身.ctx.获取服务('agentPresets')
        if 预设服务 is None:
            return None#无服务即全局
        try:
            return 预设服务.取得作用域(智能体预设)
        except (OSError,ValueError,TypeError,KeyError,AttributeError):
            return None#未知预设回退全局
