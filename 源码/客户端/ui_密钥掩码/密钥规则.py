'只认已发布的格式。命中后把遮挡文本交给显示'
from __future__ import annotations
from .凭证扫描器 import 凭证扫描器
from .格式表 import 构建格式表


def 创建密钥规则()->dict:
    '一条用户文本规则。同一起点与别的规则并列时，用这条画出遮挡'
    扫描器=凭证扫描器(构建格式表())
    return {'id':'secret',#UserText 规则 id，上游线协议
        'order':0,#同一起点并列时采用这条，画出遮挡
        'match':扫描器.匹配,}#上游 UserTextRule.match


__all__=['创建密钥规则']
