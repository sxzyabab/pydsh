'浏览器侧登记密钥规则和遮挡节点'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .凭证扫描器 import 凭证扫描器
lazy from .凭证掩码 import 掩码字符
lazy from .凭证格式 import (#字符类位，用来编 ASCII 查找表
    密钥类,
    字母数字,
    单词,
    字母数字横线,
    大写字母数字,
    标签,
    方案,
    小写,
    用户,
    密码,
    凭证格式列表,
)
lazy from . import 格式表
lazy from .格式表 import 格式表工具
lazy from .密钥文本 import 掩码段
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['密钥掩码界面插件']


class 密钥掩码界面插件:
    '把密钥规则登记进用户文本，并在文本节点槽上挂遮挡显示'
    依赖=['slots','uiConversation']

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        if 格式表.已编译 is not None:
            扫描表=格式表.已编译
        else:
            字面量=[]
            种类=[]
            形状=[]
            游程=[]
            最小=[]
            最大=[]
            for 项 in 凭证格式列表:
                字面量.append(项['字面'])
                种类.append(项['种类'])
                形状.append(项['形状'])
                游程.append(项['游程'])
                最小.append(项['最小'])
                最大.append(项['最大'])

            def 合成字面交替(字面列表:list)->str:
                '共享前导字符收成一组，组内不再加量词，避免回溯'
                分组={}
                for 字面 in 字面列表:
                    if 字面:
                        首字符=字面[0]
                        余下=字面[1:]
                    else:
                        首字符=''
                        余下=''
                    分组.setdefault(首字符,[]).append(余下)
                交替片段=[]
                for 首字符,余下列表 in 分组.items():
                    if len(余下列表)==1:
                        交替片段.append(格式表工具.转义字面(首字符+余下列表[0]))
                    else:
                        交替片段.append(格式表工具.转义字面(首字符)+'(?:'+合成字面交替(余下列表)+')')
                return '|'.join(交替片段)

            结尾=[0]*(128*128)
            共享=[None]*(128*128)
            for 序号,字面 in enumerate(字面量):
                结尾键=ord(字面[-2])*128+ord(字面[-1])
                已有序号=结尾[结尾键]
                if 已有序号==0:
                    结尾[结尾键]=序号+1
                else:
                    if 已有序号>0:
                        共享[结尾键]=[已有序号-1]
                        结尾[结尾键]=-1
                    共享[结尾键].append(序号)
            长度=[]
            重叠=[]
            for 字面 in 字面量:
                长度.append(len(字面))
                长度值=len(字面)-1
                重叠长度=0
                while 长度值>0:
                    后缀=字面[-长度值:]
                    命中=False
                    for 其他 in 字面量:
                        if 其他.startswith(后缀):
                            重叠长度=长度值
                            命中=True
                            break
                    if 命中:
                        break
                    长度值-=1
                重叠.append(重叠长度)
            类位表=[0]*128
            for 码元 in range(128):
                是大写=65<=码元<=90
                是小写=97<=码元<=122
                是数字=48<=码元<=57
                是字母数字=是大写 or 是小写 or 是数字
                #空白、斜杠、@、问号、井号以外，地址用户名和密码才能用
                非地址分隔=not (
                    (9<=码元<=13) or 码元==32 or 码元==47 or 码元==64 or 码元==63 or 码元==35
                )
                类位=0
                if 是字母数字 or 码元==95 or 码元==45:
                    类位|=密钥类
                if 是字母数字:
                    类位|=字母数字
                if 是字母数字 or 码元==95:
                    类位|=单词
                if 是字母数字 or 码元==45:
                    类位|=字母数字横线
                if 是大写 or 是数字:
                    类位|=大写字母数字
                if 是大写 or 是数字 or 码元==32:
                    类位|=标签
                if 是小写 or 是数字 or 码元==43 or 码元==46 or 码元==45:
                    类位|=方案
                if 是小写:
                    类位|=小写
                if 非地址分隔 and 码元!=58:
                    类位|=用户
                if 非地址分隔:
                    类位|=密码
                类位表[码元]=类位
            扫描表={
                '字符类':类位表,
                '字面量':字面量,
                '字面长度':长度,
                '字面种类':种类,
                '字面形状':形状,
                '字面游程':游程,
                '字面最小':最小,
                '字面最大':最大,
                '字面重叠':重叠,
                '前缀源':合成字面交替(字面量),
                '结尾':结尾,
                '共享结尾':共享,
            }
            格式表.已编译=扫描表
        扫描器=凭证扫描器(扫描表)
        上下文.uiConversation.userText.register({'id':'secret',#UserText 规则 id，上游线协议
            'order':0,#同一起点并列时采用这条，画出遮挡
            'match':扫描器.匹配,})#上游 UserTextRule.match

        def 呈现(属性:dict)->dict:
            '展开时给出原文，否则把遮挡串拆成保留段和掩码段，交互时带上控件文字'
            节点=属性['节点']
            原文=属性['原文']
            交互=属性['交互']
            已展开原文=属性.get('已展开原文')
            if 交互 and 已展开原文==原文:
                展开=True
            else:
                展开=False
            if 展开:
                内容=原文
            else:
                段列表=[]
                #data.masked 是上游 UserTextDataMap.secret 的显示文本
                for 部分 in 掩码段.split(节点['data']['masked']):
                    if 部分=='':
                        continue
                    段列表.append({'遮挡':部分.startswith(掩码字符),'文本':部分})
                内容=段列表
            标签键=None
            if 交互:
                #上游词典键是 secret.hide / secret.reveal，这边还没接词典
                if 展开:
                    标签键='隐藏密钥'
                else:
                    标签键='显示密钥'
            return {'展开':展开,'内容':内容,'标签键':标签键}

        def 登记节点()->object:
            '用户文本节点槽出现后再挂。secret 是上游节点 id'
            return 上下文.slots.register({
                'name':'conversation.user.text.node',#上游槽名
                'key':'secret',#上游 UserText 节点 id
                'priority':100,#与上游登记相同的优先级
            },呈现)

        #回调交给槽位，等声明出现。不许用 lambda，所以留这个函数
        上下文.slots.inject('conversation.user.text.node',登记节点)

default=密钥掩码界面插件
