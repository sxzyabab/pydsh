'安装对话框：打开、填写规格、选择注册表、检查与启动'
from uuid import uuid4
from ...启动.插件装载 import 注册表网址
from .装载存储 import (
    官方选择,
    变化事件,
    已问镜像,
    是否安装待决,
    服务结果,
    新空闲,
    再规格,
    镜像恢复注册表,
)

__all__=['装载对话框面']

class 装载对话框面:
    '安装对话框的规格、注册表与检查'

    def 打开安装(自身):
        '打开安装对话框'
        自身.打开对话框()

    def 从标签安装(自身,目标):
        '用别处确认过的版本打开对话框并开始检查。这次的源不记住'
        if 自身.打开对话框() is not True:
            return
        自身.临时注册表='registry' in 目标 and 目标['registry'] is not None
        安装=自身.状态.安装
        安装.规格=目标['spec']
        安装.已确认={'title':目标['title'],'version':目标['version']}
        if 'registry' in 目标 and 目标['registry'] is not None:
            安装.注册表={'kind':'custom','url':目标['registry']}
        自身.上下文.广播(变化事件)
        自身.跑安装()

    def 关闭安装(自身):
        '立刻藏起。检查中则丢掉。Host 拥有的安装改为取消'
        安装=自身.状态.安装
        if 是否安装待决(安装.阶段):
            安装.打开=False
            自身.上下文.广播(变化事件)
            自身.取消安装()
            return
        if 安装.阶段=='checking':
            自身.注册表读取=None
        自身.状态.安装=新空闲()
        自身.上下文.广播(变化事件)

    def 编辑安装规格(自身,文本):
        '检查或安装中不能改。有结果之后改字等于重新开始'
        安装=自身.状态.安装
        if 安装.阶段=='checking' or 是否安装待决(安装.阶段):
            return
        if 安装.阶段=='idle':
            安装.规格=文本
            安装.输入错误=None
            安装.主体=None
            自身.上下文.广播(变化事件)
            return
        下一=再规格(安装)
        下一.规格=文本
        下一.主体=None
        自身.状态.安装=下一
        自身.上下文.广播(变化事件)

    def 切换注册表选项(自身):
        '折叠或展开注册表选项'
        安装=自身.状态.安装
        安装.注册表展开=安装.注册表展开 is not True
        自身.上下文.广播(变化事件)

    def 选择注册表(自身,选择):
        '指定这次先问的源，或自己填一个'
        if 自身.状态.安装.阶段!='idle':
            return
        自身.临时注册表=False
        安装=自身.状态.安装
        安装.注册表=选择
        安装.注册表错误=False
        自身.上下文.广播(变化事件)

    def 更换注册表(自身):
        '失败屏回到规格，并展开注册表选项'
        安装=自身.状态.安装
        if 安装.阶段=='failed':
            下一=再规格(安装)
            下一.注册表展开=True
            自身.状态.安装=下一
            自身.上下文.广播(变化事件)

    def 改用镜像(自身):
        'GitHub 连不上时回到空规格，并改问提供的大陆镜像'
        安装=自身.状态.安装
        镜像=镜像恢复注册表(安装)
        if 镜像=='缺席':
            return
        恢复=再规格(安装)
        恢复.规格=''
        恢复.镜像恢复=True
        if 已问镜像(安装):
            自身.状态.安装=恢复
            自身.上下文.广播(变化事件)
            return
        注册表={'kind':'offered','registry':镜像}
        自身.注册表记忆=注册表
        恢复.注册表=注册表
        自身.状态.安装=恢复
        自身.上下文.广播(变化事件)

    def 打开对话框(自身):
        '新对话框从上次用过的源开始，并读取 Host 提供的源。藏起的安装原样打开'
        开始=自身.状态.安装.请求标识 is None
        if 开始:
            自身.临时注册表=False
            记得=自身.注册表记忆
            选择=官方选择 if 记得 is None else 记得
            安装=新空闲()
            安装.打开=True
            安装.注册表=选择
            自身.状态.安装=安装
            自身.上下文.广播(变化事件)
            读取={'choice':安装.注册表}
            自身.注册表读取=读取
            自身.读注册表(读取)
        else:
            自身.状态.安装.打开=True
            自身.上下文.广播(变化事件)
        自身.核对安装()
        return 开始

    def 打开目录安装(自身,包,目标,启用):
        '用目录里的精确目标重开安装对话框'
        # 正在检查或安装中则只重新打开
        if 自身.已拆除:
            return
        阶段=自身.状态.安装.阶段
        if 阶段=='checking' or 是否安装待决(阶段):
            自身.状态.安装.打开=True
            自身.上下文.广播(变化事件)
            return
        # 用目录里的目标拼主体，然后开始安装
        记得=自身.注册表记忆
        注册表=官方选择 if 记得 is None else 记得
        本地=目标['spec'].startswith('link:')
        主体={
            'status':'accepted',
            'kind':'path' if 本地 else 'registry',
            'name':包['name'],
            'version':目标['version'],
            'bundle':True,
            'spec':目标['spec'],
            'registry':注册表['url'] if 注册表['kind']=='custom' else 注册表['registry'],
            'selection':启用,
        }
        if not 本地:
            主体['saveExact']=True
        安装=新空闲()
        安装.打开=True
        安装.规格=主体['spec']
        安装.注册表=注册表
        安装.主体=主体
        自身.状态.安装=安装
        自身.上下文.广播(变化事件)
        读取={'choice':注册表}
        自身.注册表读取=读取
        自身.读注册表(读取)
        自身.跑安装()

    def 跑安装(自身):
        '先让 Host 读规格，接受后再安装。失败屏上再跑一次'
        状态=自身.状态
        安装=状态.安装
        规格=安装.规格.strip()
        # 进行中、空规格、已列出，或手填源不像网址：停
        if 安装.阶段=='checking' or 是否安装待决(安装.阶段) or 规格=='':
            return
        已列=None
        for 包 in 状态.包表:
            if 包['name']==规格:
                已列=包
                break
        目录主体=None
        主体=安装.主体
        if 主体 is not None and 'selection' in 主体 and 主体.get('spec')==规格:
            目录主体=主体
        if 已列 is not None and 已列.get('availability')!='missing' and 目录主体 is None:
            问题='shipped' if 已列.get('availability')=='installation' else 'already-installed'
            安装.阶段='idle'
            安装.输入错误={'problem':问题,'reason':规格}
            自身.上下文.广播(变化事件)
            return
        选择=安装.注册表
        手填=选择['url'].strip() if 选择['kind']=='custom' else None
        if 手填 is not None and 注册表网址.match(手填) is None:
            安装.阶段='idle'
            安装.注册表错误=True
            安装.注册表展开=True
            自身.上下文.广播(变化事件)
            return
        # 清掉上一轮结果，标成正在检查
        安装.阶段='checking'
        安装.输入错误=None
        安装.主体=目录主体
        安装.运行表=[]
        安装.详情展开=False
        安装.尝试=None
        安装.注册表展开=False
        安装.已安装=None
        安装.已安装版本=None
        安装.需重启=False
        安装.失败=None
        安装.已允许构建=[]
        自身.上下文.广播(变化事件)
        读取=自身.注册表读取
        if 读取 is not None and 选择 is 读取['choice'] and 读取.get('done') is True:
            if 自身.已拆除 or 自身.注册表读取 is not 读取:
                return
        当前选择=自身.状态.安装.注册表
        if 当前选择['kind']=='custom':
            选定={**当前选择,'url':当前选择['url'].strip()}
        else:
            选定=当前选择
        注册表=选定['url'] if 选定['kind']=='custom' else 选定['registry']
        if 自身.临时注册表 is not True:
            自身.注册表记忆=选定
        # 目录目标直接装；否则请 Host 读规格，拒绝就停在输入错误
        if 目录主体 is not None:
            自身.开始安装({**目录主体,'registry':注册表})
            return
        def 检查规格():
            '请 Host 读这个规格'
            return 自身.上下文.pluginManager.检查规格(规格,{'registry':注册表},None)
        检查=服务结果(检查规格)
        if 自身.已拆除:
            return
        if 检查.get('ok') is not True:
            安装=自身.状态.安装
            安装.阶段='idle'
            安装.输入错误={'problem':'unknown','reason':检查['error']['message']}
            自身.上下文.广播(变化事件)
            return
        if 检查['value']['status']=='refused':
            问题=检查['value']['problem']
            原因=检查['value']['reason']
            输入错误={'problem':问题,'reason':原因}
            if 检查['value'].get('registries') is not None:
                输入错误['registries']=检查['value']['registries']
            安装=自身.状态.安装
            安装.阶段='idle'
            安装.输入错误=输入错误
            自身.上下文.广播(变化事件)
            return
        自身.开始安装({'spec':规格,**检查['value']})
