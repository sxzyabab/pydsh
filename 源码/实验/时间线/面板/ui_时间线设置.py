'时间线设置。写入走配置表单的 mutate，不另造一套模式库'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,h2,input,label,option,select,span,textarea
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..策略.策略 import 语言选项,进度精度选项
lazy from ..策略.默认 import 默认文案
lazy from ..样式_时间线 import 样式模块,所有样式

__all__=['时间线设置']


class 设置行(label):
    '一行设置：标签加控件'
    def __init__(自身,文字:str,*控件:object):
        '控件由调用方给'
        super().__init__({'class':'timeline-setting','data-dsh-css':样式模块},span({},文字),*控件)


class 开关行(label):
    '一行勾选：复选框加说明'
    def __init__(自身,框属性:dict,文字:str):
        '复选框属性由调用方给'
        super().__init__({'class':'timeline-switch-control','data-dsh-css':样式模块},input(框属性),span({},文字))


class 提示词区(div):
    '一段提示词设置：标题加编辑框，可带恢复按钮'
    def __init__(自身,*子节点:object):
        '子节点随这一轮数据变'
        super().__init__({'class':'timeline-task-prompt','data-dsh-css':样式模块},*子节点)


class 时间线设置(组件):
    '插件详情里的时间线设置'
    __样式表__=所有样式
    必需份额=('form',)

    def 渲染(自身)->object:
        '表单字段对应插件配置的键'
        表单=自身.属性['form']
        快照=表单.读描述()
        根属性={'class':'dsh-timeline timeline-settings','data-dsh-css':样式模块}
        if not isinstance(快照,dict) or 快照.get('status')=='unavailable' or 快照.get('value') is None:
            return div(根属性,h2({},'时间线设置'),
                div({'class':'timeline-notice','data-dsh-css':样式模块},'时间线设置不可用，请启用插件后重新连接'))
        值=快照['value']
        可写=快照.get('writable') is True
        因子=值.get('rollupFactors')
        层级=值.get('levelPrompts')
        return div(根属性,
            h2({},'时间线设置'),
            自身.开关('生成定时报告',值.get('reportsEnabled'),可写,'reportsEnabled',表单),
            自身.开关('分段进度条',值.get('segmentedProgress'),可写,'segmentedProgress',表单),
            自身.开关('自动打开侧栏',值.get('autoOpenSidebar'),可写,'autoOpenSidebar',表单),
            自身.替换待办(值.get('allowTodo') is not True,可写,表单),
            自身.语言选择(值.get('language'),可写,表单),
            自身.小数选择(值.get('progressDecimals'),可写,表单),
            自身.数字('分钟',自身.分钟(值.get('intervalMs')),可写,'intervalMs',表单,60000),
            自身.因子(因子,可写,表单),
            自身.数字('提醒智能体更新进度',值.get('reminderIterations'),可写,'reminderIterations',表单,1),
            自身.层级提示(层级,可写,表单),
            自身.长文('任务编写提示词',值.get('taskPrompt'),可写,'taskPrompt',表单,默认文案['taskPrompt']),
            自身.长文('所有层级的报告要求',值.get('summaryPrompt'),可写,'summaryPrompt',表单,默认文案['summaryPrompt']),
        )

    def 开关(自身,文字:str,当前:object,可写:bool,字段:str,表单:object)->object:
        '勾选后写一个布尔字段'
        框属性={'type':'checkbox','已变更时':自身.改开关(字段,表单)}
        if 当前 is True:
            框属性['checked']=True
        if not 可写:
            框属性['disabled']=True
        return 开关行(框属性,文字)

    def 改开关(自身,字段:str,表单:object)->可调用:
        '勾上就是真'
        def 变更(事件:object=None):
            目标=getattr(事件,'target',None) if 事件 is not None else None
            表单.set(字段,getattr(目标,'checked',None) is True)
        return 变更

    def 替换待办(自身,当前:bool,可写:bool,表单:object)->object:
        '勾上表示用时间线替代待办，也就是 allowTodo 为假'
        框属性={'type':'checkbox','已变更时':自身.改替换待办(表单)}
        if 当前 is True:
            框属性['checked']=True
        if not 可写:
            框属性['disabled']=True
        return 开关行(框属性,'替代待办清单（推荐）')

    def 改替换待办(自身,表单:object)->可调用:
        '勾上就关掉待办'
        def 变更(事件:object=None):
            目标=getattr(事件,'target',None) if 事件 is not None else None
            表单.set('allowTodo',not (getattr(目标,'checked',None) is True))
        return 变更

    def 语言选择(自身,当前:object,可写:bool,表单:object)->object:
        '任务和报告语言'
        选择属性={'已变更时':自身.改语言(表单)}
        if not 可写:
            选择属性['disabled']=True
        项列=[]
        for 语言 in 语言选项:
            项属性={'value':语言}
            if 语言==当前:
                项属性['selected']=True
            文字='跟随应用' if 语言=='ui' else 语言
            项列.append(option(项属性,文字))
        return 设置行('任务与报告语言',select(选择属性,*项列))

    def 改语言(自身,表单:object)->可调用:
        '写回语言'
        def 变更(事件:object=None):
            目标=getattr(事件,'target',None) if 事件 is not None else None
            表单.set('language',getattr(目标,'value',None))
        return 变更

    def 小数选择(自身,当前:object,可写:bool,表单:object)->object:
        '进度小数位数'
        选择属性={'已变更时':自身.改小数(表单)}
        if not 可写:
            选择属性['disabled']=True
        项列=[]
        for 位数 in 进度精度选项:
            项属性={'value':str(位数)}
            if 位数==当前:
                项属性['selected']=True
            项列.append(option(项属性,str(位数)))
        return 设置行('进度小数位数',select(选择属性,*项列))

    def 改小数(自身,表单:object)->可调用:
        '写回位数'
        def 变更(事件:object=None):
            目标=getattr(事件,'target',None) if 事件 is not None else None
            值=getattr(目标,'value',None)
            if 值 is None:
                return
            表单.set('progressDecimals',int(值))
        return 变更

    def 分钟(自身,毫秒:object)->int|str:
        '配置里的间隔是毫秒，表单按分钟填'
        if not isinstance(毫秒,(int,float)) or isinstance(毫秒,bool):
            return ''
        return int(毫秒/60000)

    def 数字(自身,文字:str,当前:object,可写:bool,字段:str,表单:object,乘:int)->object:
        '正整数设置。乘用来把分钟写回毫秒'
        框属性={'type':'number','value':str(当前 if 当前 is not None else ''),'已变更时':自身.改数字(字段,表单,乘)}
        if not 可写:
            框属性['disabled']=True
        return 设置行(文字,input(框属性))

    def 改数字(自身,字段:str,表单:object,乘:int)->可调用:
        '空的不写。非整数留给表单拒绝'
        def 变更(事件:object=None):
            目标=getattr(事件,'target',None) if 事件 is not None else None
            文=getattr(目标,'value',None)
            if 文 is None or 文=='':
                return
            表单.set(字段,int(文)*乘)
        return 变更

    def 因子(自身,当前:object,可写:bool,表单:object)->object:
        '汇总倍数用逗号分开。写回浮点列表'
        框属性={'type':'text','已变更时':自身.改因子(表单)}
        if not 可写:
            框属性['disabled']=True
        if isinstance(当前,list):
            框属性['value']=','.join(str(项) for 项 in 当前)
        return 设置行('报告层级',input(框属性))

    def 改因子(自身,表单:object)->可调用:
        '空段丢掉。非法数字让表单自己拒绝'
        def 变更(事件:object=None):
            目标=getattr(事件,'target',None) if 事件 is not None else None
            文=getattr(目标,'value','') or ''
            因子=[]
            for 段 in 文.split(','):
                段=段.strip()
                if 段=='':
                    continue
                因子.append(float(段))
            表单.set('rollupFactors',因子)
        return 变更

    def 层级提示(自身,当前:object,可写:bool,表单:object)->object:
        '每一层一段，空行分隔'
        框属性={'已变更时':自身.改层级(表单)}
        if not 可写:
            框属性['disabled']=True
        文本=''
        if isinstance(当前,list):
            文本='\n\n'.join(当前)
        return 提示词区(span({},'附加要求'),textarea(框属性,文本))

    def 改层级(自身,表单:object)->可调用:
        '空段丢掉'
        def 变更(事件:object=None):
            目标=getattr(事件,'target',None) if 事件 is not None else None
            文=getattr(目标,'value','') or ''
            段表=[]
            for 段 in 文.split('\n\n'):
                if 段.strip()!='':
                    段表.append(段)
            表单.set('levelPrompts',段表)
        return 变更

    def 长文(自身,文字:str,当前:object,可写:bool,字段:str,表单:object,默认:str)->object:
        '多行提示词。旁边可以恢复默认'
        框属性={'已变更时':自身.改长文(字段,表单)}
        if not 可写:
            框属性['disabled']=True
        恢复属性={'type':'button','被点击时':自身.恢复长文(字段,表单,默认)}
        if not 可写:
            恢复属性['disabled']=True
        return 提示词区(span({},文字),
            textarea(框属性,当前 or ''),button(恢复属性,'恢复默认'))

    def 改长文(自身,字段:str,表单:object)->可调用:
        '把文本写回这个字段'
        def 变更(事件:object=None):
            目标=getattr(事件,'target',None) if 事件 is not None else None
            表单.set(字段,getattr(目标,'value',''))
        return 变更

    def 恢复长文(自身,字段:str,表单:object,默认:str)->可调用:
        '恢复这份字段的默认写作要求'
        def 点击_默认按钮(事件:object=None):
            表单.set(字段,默认)
        return 点击_默认按钮
