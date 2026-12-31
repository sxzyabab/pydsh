'上手引导把充值余额和赠金都算进可用额度'
from __future__ import annotations
lazy from decimal import Decimal

__all__=['上手引导余额工具']

class 上手引导余额工具:
    '上手引导可用额度判定'

    @staticmethod
    def 有上手引导额度(余额:object)->bool:
        '还在查询时不当成零。任一钱包大于零即有额度'
        if isinstance(余额,dict) is False or 余额.get('status')!='ready':
            return False
        钱包=list(余额.get('value') or [])
        钱包.extend(余额.get('bonusWallets') or [])
        for 项 in 钱包:
            if Decimal(项['balance'])>0:
                return True
        return False
