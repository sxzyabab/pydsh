'安装对话框的规格、引导和注册表一页'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import button,code,div,fieldset,input,label,li,ol,p,span
lazy from ..ui_基础界面组件 import 描边图标集,具名图标
lazy from ..ui_基础界面组件 import 摆位规格
lazy from ..ui_基础界面组件 import 按钮
lazy from .常量 import 样式模块
lazy from .构件 import 图标工具
lazy from .呈现 import 注册表展示
lazy from .装载存储 import 官方注册表选择,自填注册表选择,注册表工具
if 仅类型检查:
    from .装载存储 import 安装状态

__all__=['规格页']


class 规格页:
    '规格输入、安装引导与安装源选择这一页'

    @staticmethod
    def 画(自身,安装:安装状态,锚名:str)->dict:
        '规格、引导和注册表。输入框的监听都写进描述；注册表按锚名贴在源钮上'
        # 规格、模板提示，以及输入和回车
        检查中=安装.阶段=='checking'
        空=安装.规格.strip()==''
        选择=安装.注册表
        已解析=None if 安装.注册表组 is None else 安装.注册表组.已解析
        选中名='自定义地址' if isinstance(选择,自填注册表选择) else 注册表展示.从(选择.首问注册表(),已解析).名称
        句=None if 安装.输入错误 is None else 安装.输入错误.句(已解析)
        if 安装.规格=='https://github.com/author/dsh-plugin':
            模板提示='请替换为实际的 Git 仓库地址'
        elif 安装.规格=='/Users/name/my-plugin':
            模板提示='请替换为本机插件目录的实际路径'
        else:
            模板提示=None

        def 改规格(事件:object):
            '把输入交回控制器'
            自身.规格.编辑规格(事件.target.value)

        def 规格键(事件:object):
            '非组合中的回车开始安装'
            if 自身.组合守卫(事件):
                return
            if 事件.key=='Enter' and not 空 and not 检查中:
                自身.规格.运行安装()

        框属性={
            'type':'text',
            'id':'plugin-install-spec',
            'data-modal-autofocus':'',
            'value':安装.规格,
            'placeholder':'例如 dsh-plugin-whale-pet',
            'disabled':检查中,
            'aria-label':'插件包名' if 安装.镜像恢复 else '包名或地址',
            'aria-invalid':'true' if 安装.输入错误 is not None else 'false',
            '输入中时':改规格,
            '键按下时':规格键,
        }
        if 安装.镜像恢复 is True:
            框属性['autoFocus']=True
        体子=[div({'class':'installField','data-dsh-css':样式模块},input(框属性))]
        if 句 is not None:
            体子.append(p({'data-dsh-css':样式模块,'class':'inputError','role':'alert'},句))
        elif 模板提示 is not None:
            体子.append(p({'data-dsh-css':样式模块,'class':'templateHint','role':'status'},模板提示))

        # 引导开关和安装源按钮
        def 翻引导(事件:object=None):
            '展开或收起引导'
            自身.引导开=自身.引导开 is not True
            自身.刷新()

        引导子=[]
        箭=图标工具.画(描边图标集.下箭头,12,类名='guideChevron',隐藏=True,模块=True)
        if 箭 is not None:
            引导子.append(箭)
        引导子.append(span({},'收起引导' if 自身.引导开 else '插件安装引导和示例'))
        引导钮=button({
            'type':'button',
            'class':'guideToggle',
            'data-dsh-css':样式模块,
            'aria-expanded':'true' if 自身.引导开 else 'false',
            '被点击时':翻引导,
        },*引导子)
        源子=[
            span({},'安装源'),
            ' ',
            span({'class':'registryChosen','data-dsh-css':样式模块},选中名),
        ]
        源箭=图标工具.画(描边图标集.下箭头,12,类名='guideChevron',隐藏=True,模块=True)
        if 源箭 is not None:
            源子.append(源箭)

        def 点击_注册表按钮(事件:object=None):
            '展开或收起注册表'
            自身.规格.切换注册表选项()

        源钮=button({
            'type':'button',
            'class':'registryToggle',
            'data-dsh-css':样式模块,
            'aria-expanded':'true' if 安装.注册表展开 else 'false',
            'aria-haspopup':'dialog',
            'disabled':检查中,
            '被点击时':点击_注册表按钮,
        },*源子)
        体子.append(div({'data-dsh-css':样式模块,'class':'optionsRow'},引导钮,源钮,样式={'anchor-name':锚名}))
        # 展开时给出可填入的示例
        if 自身.引导开:

            def 填入(事件:object=None):
                '把示例填进规格'
                自身.规格.编辑规格('dsh-plugin-whale-pet')

            项子=[div({'data-dsh-css':样式模块,'class':'guideMain'},
                span({'data-dsh-css':样式模块,'class':'guideTitle'},'填入插件 npm 包名'),
                span({'data-dsh-css':样式模块,'class':'guideHint'},'插件包名即 npm 包名（如 dsh-xxx 或 @作者/插件名），社区插件的 README 安装命令中 dsh plugin add 或 pnpm add 之后的部分。'),
                span({'class':'guideExample','data-dsh-css':样式模块},
                    span({'class':'guideExampleLabel','data-dsh-css':样式模块},'示例：'),
                    code({},'dsh-plugin-whale-pet'),
                ),
            )]
            项子.append(按钮('填入示例',变体='outline',尺寸='sm',禁用=检查中,按下=填入))
            体子.append(div({'data-dsh-css':样式模块,'class':'guide','data-install-guide':''},
                ol({'data-dsh-css':样式模块,'class':'guideList'},li({'data-dsh-css':样式模块,'class':'guideItem'},*项子)),
            ))
        # 展开时列出提供的源和自定义地址
        if 安装.注册表展开 is True and 安装.阶段=='idle':
            面板子=[]
            for 候选 in 注册表工具.提供(安装.注册表组):
                选中=isinstance(选择,官方注册表选择) and 选择.注册表 is 候选.注册表

                def 选这项(事件:object=None,项:官方注册表选择=候选):
                    '选一个提供的源'
                    if isinstance(选择,自填注册表选择):
                        自身.自定义草稿=选择.网址
                    自身.规格.选择注册表(项)

                对=注册表展示.从(候选.注册表,已解析)
                if 对.名称==对.主机:
                    题=span({'class':'registryTitle','data-dsh-css':样式模块},对.名称)
                else:
                    题=span({'class':'registryTitle','data-dsh-css':样式模块},
                        对.名称+' ',
                        span({'class':'registryHint','data-dsh-css':样式模块},对.主机),
                    )
                面板子.append(label({
                    'class':'registryOption',
                    'data-dsh-css':样式模块,
                    'data-checked':'true' if 选中 else 'false',
                },input({
                    'type':'radio',
                    'name':'plugin-registry',
                    'checked':选中,
                    '已变更时':选这项,
                }),题))

            def 选自定义(事件:object=None):
                '改用自己填的地址'
                自身.规格.选择注册表(自填注册表选择(网址=自身.自定义草稿))

            def 改自定义(事件:object):
                '把自填地址交给控制器'
                自身.规格.选择注册表(自填注册表选择(网址=事件.target.value))

            def 自定义键(事件:object):
                '非组合中的回车开始安装'
                if 自身.组合守卫(事件):
                    return
                if 事件.key=='Enter' and not 空:
                    自身.规格.运行安装()

            自定义子=[
                label({'class':'registryCustomPick','data-dsh-css':样式模块},
                    input({
                        'type':'radio',
                        'name':'plugin-registry',
                        'checked':isinstance(选择,自填注册表选择),
                        '已变更时':选自定义,
                    }),
                    span({'class':'registryTitle','data-dsh-css':样式模块},span({},'自定义地址')),
                ),
                input({
                    'type':'text',
                    'id':'plugin-install-registry',
                    'class':'registryCustomField',
                    'data-dsh-css':样式模块,
                    'aria-label':'自定义地址',
                    'placeholder':'https://npm.example.com/',
                    'value':选择.网址 if isinstance(选择,自填注册表选择) else 自身.自定义草稿,
                    'aria-invalid':'true' if 安装.注册表错误 else 'false',
                    '输入中时':改自定义,
                    '键按下时':自定义键,
                }),
            ]
            if 安装.注册表错误 is True:
                自定义子.append(p({'data-dsh-css':样式模块,'class':'inputError','role':'alert'},'请输入以 http:// 或 https:// 开头的地址'))
            自定义子.append(span({'data-dsh-css':样式模块,'class':'registryHint'},'填写内网或私有 npm 源地址，以 http:// 或 https:// 开头。若为需要登录的源，请把凭据放在本机的 ~/.npmrc 里。'))
            面板子.append(div({
                'class':'registryOption',
                'data-dsh-css':样式模块,
                'data-checked':'true' if isinstance(选择,自填注册表选择) else 'false',
            },*自定义子))
            体子.append(fieldset({
                'data-dsh-css':样式模块,'class':'registry',
                'data-install-registry':'','aria-label':'从哪个 npm 源下载插件',
            },*面板子,样式=摆位规格(对齐='end',间隙=6,边距=12).定位样式(锚名)))
        # 安全说明和安装钮，交回模态份额
        安全子=[]
        警图=图标工具.画(具名图标.警告16,14,隐藏=True)
        if 警图 is not None:
            安全子.append(警图)
        安全子.append(span({'class':'installSafetyText','data-dsh-css':样式模块},
            span({},'请确认插件来源可信。插件在本机以你的权限运行，来源不明的插件可能损坏 DeepSeek Harness，或读取和泄露你的数据。'),
            span({},'按需安装的官方插件会在版本与 DSH 不同时提供“更新”。其他插件请先卸载再安装新版。'),
        ))
        安全=p({'class':'installSafety','data-dsh-css':样式模块,'role':'note'},*安全子)
        装钮属性={'aria-busy':'true'} if 检查中 else None
        装钮=按钮(
            '正在检查…' if 检查中 else '安装',
            变体='primary',附加类='wide',
            禁用=检查中 or 空,按下=自身.规格.运行安装,
            额外属性=装钮属性,
        )
        体=div({'data-dsh-css':样式模块,'class':'installBody'},*体子)
        脚=div({'data-dsh-css':样式模块,'class':'installFooter'},安全,装钮)
        模态属性={
            'open':安装.打开,'onClose':自身.规格.关闭,
            'title':'添加插件','closeLabel':'关闭',
            'class':'installDialog','contentClassName':'installContent',
            'children':体,'footer':脚,
        }
        if 安装.镜像恢复 is not True:
            模态属性['description']='输入插件的包名、GitHub 仓库地址或本地目录路径。'
        return 模态属性
