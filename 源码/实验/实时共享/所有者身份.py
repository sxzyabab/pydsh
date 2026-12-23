'所有者宿主只向自己的浏览器报告的身份状态'
from __future__ import annotations
__all__=['所有者登录必需','中继需升级','获取身份主体标签']

所有者登录必需='owner-login-required'
中继需升级='relay-upgrade-required'

def 获取身份主体标签(主体标识:str)->str:
    '凭据没有显示名时，用主体末段区分两个人'
    修剪=主体标识.strip()
    末段=修剪[修剪.rfind(':')+1:]
    if 末段=='':
        return 修剪
    return 末段
