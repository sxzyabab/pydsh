'交互消息在每段末尾提供显示或隐藏这一个值的控件。每次挂载从遮挡开始'
from __future__ import annotations
import re
from .凭证掩码 import 掩码字符

编译正则=re.compile
转义正则=re.escape
掩码段=编译正则('('+转义正则(掩码字符)+'+)')#连续掩码字符，用来把遮挡结果拆开画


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


__all__=['呈现']
