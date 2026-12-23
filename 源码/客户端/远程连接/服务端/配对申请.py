'进程内有界配对申请，以及批准后 Cookie 的可重试投递'
from __future__ import annotations
from collections.abc import Callable as 可调用
import hmac
import secrets
import time

__all__=['配对申请仓','匹配']

安全相等=hmac.compare_digest
字母表='23456789ABCDEFGHJKLMNPQRSTUVWXYZ'

class 配对申请仓:
    '一次插件激活私有的申请票与决定'
    def __init__(自身,限额:dict):
        '限额含寿命、容量、创建间隔、轮询间隔'
        自身.限额=限额
        自身.记录={}
        自身.下次可创建于=0

    def 创建(自身,权威:str,来源IP:str|None,凭据:dict)->dict|None:
        '同身份重复创建返回原票不续期。冲突、限速或满池返回 None'
        自身._修剪()
        已有=自身.记录.get(凭据['id'])
        if 已有 is not None:
            if 已有['authority']!=权威 or not 匹配(凭据['secret'],已有['secret']):
                return None
            return {**自身._公开(已有),'secret':已有['secret'],'pollIntervalMs':自身.限额['pollIntervalMs']}
        现在=int(time.time()*1000)
        if 现在<自身.下次可创建于 or len(自身.记录)>=自身.限额['maxRequests']:
            return None
        while True:
            码=''.join(字母表[字节&31] for 字节 in secrets.token_bytes(8))
            if all(项['code']!=码 for 项 in 自身.记录.values()):
                break
        记录={
            'id':凭据['id'],
            'secret':凭据['secret'],
            'code':码,
            'authority':权威,
            'sourceIp':来源IP,
            'expiresAt':现在+自身.限额['requestTtlMs'],
            'nextPollAt':现在+自身.限额['pollIntervalMs'],
            'outcome':{'status':'pending'},
        }
        自身.记录[记录['id']]=记录
        自身.下次可创建于=现在+自身.限额['requestIntervalMs']
        return {**自身._公开(记录),'secret':记录['secret'],'pollIntervalMs':自身.限额['pollIntervalMs']}

    def 列表(自身)->list:
        '仅未过期待批，不含私密凭据'
        自身._修剪()
        return [自身._公开(记录) for 记录 in 自身.记录.values() if 记录['outcome']['status']=='pending']

    def 决定(自身,标识:str,决定:str)->str:
        '首次决定保留。过期、已取消或已取走返回 unavailable'
        自身._修剪()
        记录=自身.记录.get(标识)
        if 记录 is None:
            return 'unavailable'
        if 记录['outcome']['status']=='pending':
            记录['outcome']={'status':'approved' if 决定=='allow' else 'denied'}
        状态=记录['outcome']['status']
        return 状态 if 状态 in ('approved','denied') else 'unavailable'

    def 轮询(自身,标识:str,密钥:str,权威:str,取消:bool,签发Cookie:可调用)->dict:
        '只有批准能签 Cookie，且每票一次。投递失败保留批准'
        自身._修剪()
        记录=自身.记录.get(标识)
        if 记录 is None or 记录['authority']!=权威 or not 匹配(密钥,记录['secret']):
            return {'status':'expired'}
        if 取消 and 记录['outcome']['status'] not in ('completed','denied'):
            记录['outcome']={'status':'cancelled'}
        if not 取消 and int(time.time()*1000)<记录['nextPollAt']:
            return {'status':'slow-down'}
        记录['nextPollAt']=int(time.time()*1000)+自身.限额['pollIntervalMs']
        if 记录['outcome']['status']=='approved':
            Cookie=签发Cookie()
            if Cookie is None:
                return {'status':'unavailable'}
            记录['outcome']={'status':'completed','cookie':Cookie}
        return 记录['outcome']

    def 清空(自身):
        '卸载时丢掉全部私密票'
        自身.记录.clear()

    def _修剪(自身):
        '删过期'
        现在=int(time.time()*1000)
        for 标识 in [键 for 键,记录 in 自身.记录.items() if 记录['expiresAt']<=现在]:
            del 自身.记录[标识]

    def _公开(自身,记录:dict)->dict:
        '待批展示字段'
        return {
            'id':记录['id'],
            'code':记录['code'],
            'authority':记录['authority'],
            'sourceIp':记录['sourceIp'],
            'expiresInMs':记录['expiresAt']-int(time.time()*1000),
        }

def 匹配(实际:str,期望:str)->bool:
    '等长再常时比较'
    左=实际.encode('utf-8')
    右=期望.encode('utf-8')
    return len(左)==len(右) and 安全相等(左,右)
