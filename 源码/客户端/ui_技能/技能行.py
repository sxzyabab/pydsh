'一条 skill 工具调用为强调摘要和说明披露'
from __future__ import annotations
lazy import json
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,pre,section,span
lazy from ..ui_基础界面组件 import 描边图标工具,描边图标集#技能字形与下箭头
lazy from ..ui_基础界面组件 import 闪烁文字,文字闪烁所有样式 as 文字闪烁样式表#行内高光
lazy from ..ui_基础界面组件 import 组件
lazy from .样式_技能行 import 样式模块,所有样式 as 技能行样式表

__all__=['技能行','样式模块','所有样式']

@数据类(frozen=True)
class 技能模型:
    '一次提交要用的全部状态'
    状态:str
    可展开:bool
    已展开:bool
    摘要:str|None
    摘要类:str
    状态文字:str|None
    运行:bool
    输出:str|None
    检视:object|None

class 技能行(组件):
    '一条 skill 工具调用为强调摘要和说明披露'
    __样式表__=(*技能行样式表,*文字闪烁样式表)

    def __init__(自身,属性:dict):
        '记下自己的展开态。一个实例只画一条调用'
        super().__init__(属性)
        自身.展开=False

    def 渲染(自身)->object:
        '卡片根带这一轮的状态，摘要行之后是展开时的说明体'
        模型=自身.取模型()
        卡片属性={
            'data-dsh-css':样式模块,
            'class':'card',
            'data-tool':'skill',
            'data-state':模型.状态,
        }
        子节点=[自身.计算行(模型)]
        if 模型.已展开:
            子节点.append(自身.计算说明(模型))
        return div(卡片属性,*子节点)

    def 取模型(自身)->技能模型:
        '从份额算出状态、摘要和展开判定'
        #缺席 phase 不算准备中，这一阶段没有参数
        属性=自身.属性
        if 属性.get('phase')=='preparing':
            return 技能模型(
                状态='preparing',可展开=False,已展开=False,
                摘要=None,摘要类='summary',状态文字='准备加载技能',
                运行=True,输出=None,检视=None,
            )

        #已结算从 call 取参数，否则用流式原文
        数据块=属性['block']
        已结算='kind' in 数据块
        if 已结算:
            调用=数据块['call'] if 'call' in 数据块 else None
            原文=None if not isinstance(调用,dict) else 调用.get('argsRaw')
        else:
            原文=数据块.get('argsRaw')
        原始参数='' if 原文 is None else 原文
        名称=自身.取技能名(原始参数,数据块['callId'])
        输出=自身.压平结果(数据块) if 已结算 else None
        错误=数据块['error'] if 'error' in 数据块 else None

        #中止、失败和还在跑各一种状态
        if not 已结算:
            状态='running'
        elif isinstance(错误,dict) and 错误.get('code')=='interrupted':
            状态='stopped'
        elif 数据块.get('isError'):
            状态='error'
        else:
            状态='ok'
        if 状态=='running':
            状态文字='正在加载技能'
        elif 状态=='error':
            状态文字='技能加载失败'
        else:
            状态文字=None

        #中止用固定句，失败用输出首行，其余用技能名
        可展开=输出 is not None
        打开=自身.展开 and 可展开
        if 状态=='stopped':
            摘要='技能加载已中止'
        elif 状态=='error' and 输出 is not None:
            摘要=输出.split('\n')[0]
        else:
            摘要=名称
        摘要类='summary'
        if 状态=='error':
            摘要类='summary errorSummary'
        elif 状态=='stopped':
            摘要类='summary stoppedSummary'
        return 技能模型(
            状态=状态,可展开=可展开,已展开=打开,
            摘要=摘要,摘要类=摘要类,状态文字=状态文字,
            运行=状态=='running',输出=输出,
            检视=属性.get('inspect'),
        )

    def 取技能名(自身,原始参数:str,调用标识:object)->object:
        '解析出的 name 取第一行。解析不出时，有参数取参数第一行，没参数用调用标识'
        if 原始参数=='':
            return 调用标识
        try:#参数可能还是截断的 JSON，截断前缀仍比换成无关目录有用
            解析=json.loads(原始参数)
        except ValueError:
            解析=None
        if isinstance(解析,dict):
            候选=解析['name'] if 'name' in 解析 else None
            if isinstance(候选,str) and 候选!='':
                return 候选.split('\n')[0]
        return 原始参数.split('\n')[0]

    def 压平结果(自身,数据块:dict)->str|None:
        '把耐久结果块压成一段正文。没有正文也没有错误时返回 None'
        片段=[]
        for 条目 in 数据块['content']:
            if isinstance(条目,dict) and 条目.get('type')=='text':
                片段.append(条目['text'])
            else:
                片段.append(json.dumps(条目,indent=2,ensure_ascii=False))
        if len(片段)==0 and 数据块['error'] is not None:
            错误体=数据块['error']
            片段.append(str(错误体['name'])+': '+str(错误体['code']))
        接合='\n'.join(片段)
        if 接合=='':
            return None
        return 接合

    def 计算行(自身,模型:技能模型)->object:
        '一行摘要。可展开时这一行是原生按钮，键盘与语义由按钮自带'
        行属性={'data-dsh-css':样式模块,'class':'row'}
        子节点=[自身.计算前导(模型)]
        if 模型.状态文字 is not None:
            子节点.append(span({'data-dsh-css':样式模块,'class':'visuallyHidden'},模型.状态文字))
        子节点.append(span({'data-dsh-css':样式模块,'class':'title'},闪烁文字('加载技能',模型.运行)))
        if 模型.摘要 is not None:
            子节点.append(span({'data-dsh-css':样式模块,'class':'separator','data-shimmer-decoration':'','aria-hidden':'true'}))
            子节点.append(span({'data-dsh-css':样式模块,'class':模型.摘要类},闪烁文字(模型.摘要,模型.运行)))
        if 模型.可展开 is not True:
            return div(行属性,*子节点)
        行属性['type']='button'
        行属性['aria-expanded']='true' if 模型.已展开 else 'false'
        行属性['被点击时']=自身.点击_行
        return button(行属性,*子节点)

    def 计算前导(自身,模型:技能模型)->object:
        '前导图标：展开只留箭头，不可展开是技能图标，可展开未打开时两图叠着换'
        技能图=描边图标工具.描边图标({'size':14,'data-dsh-css':样式模块},'0 0 17 17',[
            'M4.57788 5.77124H10.7029',#标题线
            'M4.57788 8.89819H7.91879',#短线
            {'d':'M12.1404 1.19446C12.9442 1.19446 13.6404 1.81999 13.6404 2.64465V8.89856H12.6404V2.64465C12.6404 2.42015 12.4411 2.19446 12.1404 2.19446H3.14038C2.83968 2.19446 2.64038 2.42015 2.64038 2.64465V13.0929C2.64082 13.3172 2.84001 13.5421 3.14038 13.5421H8.88159V14.5421H3.14038C2.33675 14.5421 1.6408 13.9172 1.64038 13.0929V2.64465C1.64038 1.81999 2.33651 1.19446 3.14038 1.19446H12.1404Z','fill':'currentColor'},#页
            'M12.0051 15.1056C12.0051 13.6395 10.8166 12.451 9.35059 12.451C10.8166 12.451 12.0051 11.2626 12.0051 9.79651C12.0051 11.2626 13.1936 12.451 14.6597 12.451C13.1936 12.451 12.0051 13.6395 12.0051 15.1056Z',#星
        ],14)
        前导属性={'data-dsh-css':样式模块,'class':'leading'}
        if 模型.已展开:#已展开只留箭头
            return span(前导属性,描边图标集.下箭头({'class':'chevron','data-dsh-css':样式模块}))
        if 模型.可展开 is not True:#不能展开
            return span(前导属性,技能图)
        静止=span({'data-dsh-css':样式模块,'class':'iconIdle'},技能图)
        箭头=描边图标集.下箭头({'class':'chevron chevronHover','data-dsh-css':样式模块})
        return span(前导属性,静止,箭头)

    def 计算说明(自身,模型:技能模型)->object:
        '说明卡。失败色写在正文上，检视按钮只在有回调时出现'
        说明属性={'data-dsh-css':样式模块,'class':'instructions'}
        if 模型.状态=='error':
            说明属性['data-error']='true'
        子节点=[
            section({'data-dsh-css':样式模块,'class':'instructionsCard','aria-label':'说明'},
                div({'data-dsh-css':样式模块,'class':'instructionsHeader'},'说明'),
                pre(说明属性,模型.输出),
            ),
        ]
        if 模型.检视 is not None:
            检视=模型.检视

            def 点击_检视按钮(事件:object=None):
                '桥把事件一并交来，检视本身不收参数'
                检视()

            子节点.append(button({
                'data-dsh-css':样式模块,
                'class':'inspectButton',
                'type':'button',
                '被点击时':点击_检视按钮,
            },描边图标工具.描边图标({'size':12},'0 0 16 16',[
                'M4.67398 4.25061L1.36094 7.86484C1.29085 7.9413 1.29085 8.05866 1.36094 8.13513L4.67398 11.7494',#左括号
                'M11.3262 4.25061L14.6392 7.86484C14.7093 7.9413 14.7093 8.05866 14.6392 8.13513L11.3262 11.7494',#右括号
                'M9.56222 3.62573L6.43774 12.3743',#斜线
            ],12),'查看'))
        return div({'data-dsh-css':样式模块,'class':'bodyWrap'},*子节点)

    def 点击_行(自身,事件:object):
        '整行切换展开。按钮自带 Enter 与空格'
        自身.切换展开()

    def 切换展开(自身):
        '翻转展开态。没有输出时展开没有意义，不动'
        if 自身.取模型().可展开 is not True:
            return
        自身.展开=not 自身.展开
        自身.刷新()
