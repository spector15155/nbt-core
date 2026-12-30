"""Build the standalone RHMI app bundled with the Bluetooth agent."""
import io
import zipfile
from resources import LANGUAGES, ROOT

MODEL = b'''<?xml version="1.0" encoding="utf-8"?>
<pluginApps>
  <pluginApp applicationType="VehicleInformation" applicationWeight="192" text="NBT Core">
    <entryButton action="5" id="1" model="3" imageModel="4" previewModel="13"><properties><property id="23" value="2"/></properties></entryButton>
    <actions><hmiAction id="5" target="10"/><raAction id="130"/><raAction id="131"/></actions>
    <models>
      <textIdModel id="3" textId="56001"/><imageIdModel id="4" imageId="56001"/>
      <textIdModel id="6" textId="56002"/><textIdModel id="7" textId="56003"/><textIdModel id="14" textId="56005"/>
      <raPreviewModel id="13" modelType="StatePreview" previewState="10"/>
    </models>
    <events><focusEvent id="50" target="14"/></events>
    <hmiStates><hmiState id="10" text="NBT Core" textModel="3"><components>
      <label id="12" model="14"/>
      <button id="72" model="6" action="130" text="Start"/>
      <button id="73" model="7" action="131" text="Stop"/>
    </components></hmiState></hmiStates>
  </pluginApp>
</pluginApps>'''


def archive(files):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as z:
        for name, raw in files.items():
            entry = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            z.writestr(entry, raw, compress_type=zipfile.ZIP_DEFLATED)
    return stream.getvalue()


STRINGS = {
    'en':'Start|Stop|Bluetooth agent running|Bluetooth agent stopped|Starting…|Stopping…|Could not start|Could not stop',
    'ru':'Включить|Отключить|Агент Bluetooth включён|Агент Bluetooth отключён|Включение…|Отключение…|Не удалось включить|Не удалось отключить',
    'de':'Einschalten|Ausschalten|Bluetooth-Agent aktiv|Bluetooth-Agent inaktiv|Startet…|Wird beendet…|Start fehlgeschlagen|Stopp fehlgeschlagen',
    'es':'Activar|Desactivar|Agente Bluetooth activo|Agente Bluetooth inactivo|Activando…|Desactivando…|Error al activar|Error al desactivar',
    'fr':'Activer|Désactiver|Agent Bluetooth actif|Agent Bluetooth inactif|Activation…|Désactivation…|Échec de l’activation|Échec de la désactivation',
    'it':'Attiva|Disattiva|Agente Bluetooth attivo|Agente Bluetooth inattivo|Attivazione…|Disattivazione…|Attivazione non riuscita|Disattivazione non riuscita',
    'pt':'Ativar|Desativar|Agente Bluetooth ativo|Agente Bluetooth inativo|A ativar…|A desativar…|Erro ao ativar|Erro ao desativar',
    'pl':'Włącz|Wyłącz|Agent Bluetooth włączony|Agent Bluetooth wyłączony|Włączanie…|Wyłączanie…|Nie udało się włączyć|Nie udało się wyłączyć',
    'hu':'Bekapcsolás|Kikapcsolás|Bluetooth-ügynök bekapcsolva|Bluetooth-ügynök kikapcsolva|Bekapcsolás…|Kikapcsolás…|Sikertelen bekapcsolás|Sikertelen kikapcsolás',
    'tr':'Aç|Kapat|Bluetooth aracısı açık|Bluetooth aracısı kapalı|Açılıyor…|Kapatılıyor…|Açılamadı|Kapatılamadı',
}


def entry_header(module):
    texts = {}
    for lang,label in LANGUAGES.items():
        phrases = STRINGS[lang.split('-')[0]].split('|')
        assert len(phrases)==8
        texts[lang+'.txt']=('100000='+label+'\n56001=NBT Core\n'+''.join(
            f'{i}={value}\n' for i,value in enumerate(phrases,56002))).encode()
    icon = (ROOT/'hmi/assets/ui/system.png').read_bytes()
    parts = dict(Blob=module, Model=MODEL, Texts=archive(texts), Images=archive({'56001.png':icon}))
    return ''.join('static const unsigned char agentEntry'+name+'[]={\n'+
                   '\n'.join(','.join(map(str, data[i:i+32]))+',' for i in range(0,len(data),32))+'\n};\n'
                   for name, data in parts.items())
