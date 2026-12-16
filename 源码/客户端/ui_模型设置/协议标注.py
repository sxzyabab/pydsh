__all__=['协议标注']

协议标注键={
    'openai-completions':'OpenAI Chat Completions',
    'openai-responses':'OpenAI Responses',
    'anthropic-messages':'Anthropic Messages',
}

def 协议标注(协议):
    '选择器上的协议产品名。页面没命名的协议仍显示 settings.yaml 里的标识'
    if 协议 in 协议标注键:
        return 协议标注键[协议]
    return 协议
