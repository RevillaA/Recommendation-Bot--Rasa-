"""
Acciones personalizadas para el chatbot de hábitos saludables
Incluye lógica para recomendaciones y seguimiento de hábitos
"""

from typing import Any, Text, Dict, List
from rasa_sdk import Action, Tracker, FormValidationAction
from rasa_sdk.executor import CollectingDispatcher
from rasa_sdk.events import SlotSet
import random


class ValidateFormularioInicial(FormValidationAction):
    """Validación del formulario de configuración inicial"""
    
    def name(self) -> Text:
        return "validate_formulario_inicial"
    
    def validate_edad(
        self,
        slot_value: Any,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> Dict[Text, Any]:
        """Validar que la edad esté en el rango correcto"""
        try:
            edad = int(slot_value)
            if 10 <= edad <= 15:
                return {"edad": str(edad)}
            else:
                dispatcher.utter_message(text="La edad debe estar entre 10 y 15 años.")
                return {"edad": None}
        except ValueError:
            dispatcher.utter_message(text="Por favor, escribe tu edad como un número.")
            return {"edad": None}
    
    def validate_alergias(
        self,
        slot_value: Any,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> Dict[Text, Any]:
        """Validar y almacenar alergias"""
        if slot_value.lower() in ["ninguna", "no", "no tengo"]:
            return {"alergias": []}
        return {"alergias": [slot_value]}
    
    def validate_preferencias_alimenticias(
        self,
        slot_value: Any,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> Dict[Text, Any]:
        """Validar y almacenar preferencias alimenticias"""
        if slot_value.lower() in ["ninguna", "ninguno", "no", "como de todo"]:
            return {"preferencias_alimenticias": [], "usuario_configurado": True}
        return {"preferencias_alimenticias": [slot_value], "usuario_configurado": True}


class ActionProcesarComida(Action):
    """Procesar y registrar la comida del usuario"""
    
    def name(self) -> Text:
        return "action_procesar_comida"
    
    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        
        # Obtener el alimento mencionado
        alimento = next(tracker.get_latest_entity_values("alimento"), None)
        
        if not alimento:
            dispatcher.utter_message(text="¿Qué alimento comiste? Por ejemplo: 'Comí manzana'")
            return []
        
        # Palabras clave para detectar frutas y vegetales
        frutas = ["manzana", "plátano", "naranja", "pera", "uva", "fresa", "sandía", "melón", "durazno", "fruta"]
        vegetales = ["zanahoria", "brócoli", "lechuga", "tomate", "espinaca", "verdura", "ensalada", "vegetal"]
        
        alimento_lower = alimento.lower()
        
        # Actualizar contadores
        frutas_consumidas = tracker.get_slot("frutas_consumidas_hoy") or 0
        vegetales_consumidos = tracker.get_slot("vegetales_consumidos_hoy") or 0
        
        eventos = [SlotSet("ultima_comida", alimento)]
        
        # Detectar si es fruta
        if any(fruta in alimento_lower for fruta in frutas):
            frutas_consumidas += 1
            eventos.append(SlotSet("frutas_consumidas_hoy", frutas_consumidas))
            dispatcher.utter_message(text=f"¡Genial! Las frutas son súper importantes. Llevas {int(frutas_consumidas)} hoy.")
        
        # Detectar si es vegetal
        elif any(vegetal in alimento_lower for vegetal in vegetales):
            vegetales_consumidos += 1
            eventos.append(SlotSet("vegetales_consumidos_hoy", vegetales_consumidos))
            dispatcher.utter_message(text=f"¡Excelente! Los vegetales te dan mucha energía. Llevas {int(vegetales_consumidos)} hoy.")
        
        return eventos


class ActionProcesarEjercicio(Action):
    """Procesar y registrar el ejercicio del usuario"""
    
    def name(self) -> Text:
        return "action_procesar_ejercicio"
    
    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        
        # Obtener el ejercicio mencionado
        ejercicio = next(tracker.get_latest_entity_values("ejercicio"), None)
        
        if not ejercicio:
            dispatcher.utter_message(text="¿Qué ejercicio hiciste? Por ejemplo: 'Corrí 20 minutos'")
            return []
        
        # Intentar extraer minutos del ejercicio
        minutos = 30  # Valor por defecto
        if "minuto" in ejercicio.lower():
            try:
                # Buscar números en el texto
                import re
                numeros = re.findall(r'\d+', ejercicio)
                if numeros:
                    minutos = int(numeros[0])
            except:
                pass
        
        minutos_hoy = tracker.get_slot("minutos_ejercicio_hoy") or 0
        minutos_hoy += minutos
        
        # Mensajes motivacionales según minutos
        if minutos_hoy >= 60:
            mensaje = f"¡WOW! Ya llevas {int(minutos_hoy)} minutos de ejercicio hoy. ¡Eres una estrella! "
        elif minutos_hoy >= 30:
            mensaje = f"¡Muy bien! Llevas {int(minutos_hoy)} minutos de actividad. ¡Sigue así! "
        else:
            mensaje = f"¡Buen inicio! Llevas {int(minutos_hoy)} minutos. Intenta llegar a 30 min al día."
        
        dispatcher.utter_message(text=mensaje)
        
        return [
            SlotSet("ultimo_ejercicio", ejercicio),
            SlotSet("minutos_ejercicio_hoy", minutos_hoy),
            SlotSet("dias_sin_ejercicio", 0)
        ]


class ActionRecomendarComida(Action):
    """Generar recomendación personalizada de comida"""
    
    def name(self) -> Text:
        return "action_recomendar_comida"
    
    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        
        # Obtener preferencias y alergias
        alergias = tracker.get_slot("alergias") or []
        preferencias = tracker.get_slot("preferencias_alimenticias") or []
        frutas_hoy = tracker.get_slot("frutas_consumidas_hoy") or 0
        vegetales_hoy = tracker.get_slot("vegetales_consumidos_hoy") or 0
        
        # Base de datos simple de comidas saludables
        comidas_saludables = [
            {
                "nombre": "Ensalada de pollo con vegetales",
                "ingredientes": ["pollo", "lechuga", "tomate", "zanahoria"],
                "beneficio": "Rica en proteínas y vitaminas"
            },
            {
                "nombre": "Wrap de atún con aguacate",
                "ingredientes": ["atún", "aguacate", "tortilla integral"],
                "beneficio": "Alto en omega-3 y grasas saludables"
            },
            {
                "nombre": "Bowl de quinoa con verduras",
                "ingredientes": ["quinoa", "brócoli", "pimiento", "zanahoria"],
                "beneficio": "Completo en proteínas vegetales"
            },
            {
                "nombre": "Pasta integral con salsa de tomate y albahaca",
                "ingredientes": ["pasta integral", "tomate", "albahaca"],
                "beneficio": "Energía de carbohidratos complejos"
            },
            {
                "nombre": "Smoothie de frutas con yogurt",
                "ingredientes": ["plátano", "fresas", "yogurt", "avena"],
                "beneficio": "Rico en calcio y fibra"
            }
        ]
        
        # Filtrar según alergias y preferencias
        comidas_disponibles = []
        for comida in comidas_saludables:
            # Verificar que no contenga alergias
            tiene_alergia = any(alergia.lower() in ing.lower() 
                               for alergia in alergias 
                               for ing in comida["ingredientes"])
            
            # Verificar que no contenga preferencias negativas
            tiene_preferencia_negativa = any(pref.lower() in ing.lower() 
                                            for pref in preferencias 
                                            for ing in comida["ingredientes"])
            
            if not tiene_alergia and not tiene_preferencia_negativa:
                comidas_disponibles.append(comida)
        
        # Si no hay comidas disponibles, dar recomendación general
        if not comidas_disponibles:
            comidas_disponibles = comidas_saludables
        
        # Seleccionar comida aleatoria
        comida = random.choice(comidas_disponibles)
        
        # Generar mensaje
        mensaje = f"Te recomiendo: **{comida['nombre']}**\n\n"
        mensaje += f"{comida['beneficio']}\n\n"
        
        # Agregar consejo personalizado
        if frutas_hoy < 2:
            mensaje += "Recuerda: intenta comer al menos 2 frutas al día. ¡Agrégalas como snack!"
        elif vegetales_hoy < 2:
            mensaje += "Recuerda: los vegetales deben estar en cada comida principal. ¡Son súper importantes!"
        else:
            mensaje += "¡Vas muy bien con tu alimentación hoy! Sigue así."
        
        dispatcher.utter_message(text=mensaje)
        
        return []


class ActionRecomendarEjercicio(Action):
    """Generar recomendación personalizada de ejercicio"""
    
    def name(self) -> Text:
        return "action_recomendar_ejercicio"
    
    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        
        edad = tracker.get_slot("edad")
        minutos_hoy = tracker.get_slot("minutos_ejercicio_hoy") or 0
        
        # Base de ejercicios para adolescentes
        ejercicios = [
            {
                "nombre": "Caminata rápida",
                "duracion": "30 minutos",
                "descripcion": "Camina a paso rápido por tu vecindario o parque. Puedes escuchar música.",
                "beneficio": "Mejora tu resistencia cardiovascular"
            },
            {
                "nombre": "Baile",
                "duracion": "20-30 minutos",
                "descripcion": "Pon tu música favorita y ¡a bailar! No importa el estilo.",
                "beneficio": "Quema calorías mientras te diviertes"
            },
            {
                "nombre": "Bicicleta",
                "duracion": "30-45 minutos",
                "descripcion": "Paseo en bicicleta por rutas seguras de tu zona.",
                "beneficio": "Fortalece las piernas y mejora la respiración"
            },
            {
                "nombre": "Rutina de ejercicios en casa",
                "duracion": "20 minutos",
                "descripcion": "10 jumping jacks, 10 sentadillas, 10 abdominales. Repite 3 veces.",
                "beneficio": "Fortalece todo el cuerpo sin necesidad de equipo"
            },
            {
                "nombre": "Jugar fútbol o baloncesto",
                "duracion": "45 minutos",
                "descripcion": "Organiza un partido con amigos o familia.",
                "beneficio": "Ejercicio completo más diversión social"
            },
            {
                "nombre": "Yoga para principiantes",
                "duracion": "15-20 minutos",
                "descripcion": "Sigue un video de yoga en YouTube. Perfecto para la flexibilidad.",
                "beneficio": "Reduce el estrés y mejora la postura"
            }
        ]
        
        # Seleccionar ejercicio aleatorio
        ejercicio = random.choice(ejercicios)
        
        # Generar mensaje
        mensaje = f"**Actividad recomendada: {ejercicio['nombre']}**\n\n"
        mensaje += f"Duración: {ejercicio['duracion']}\n\n"
        mensaje += f"{ejercicio['descripcion']}\n\n"
        mensaje += f"Beneficio: {ejercicio['beneficio']}\n\n"
        
        # Agregar motivación según su progreso
        if minutos_hoy >= 30:
            mensaje += "¡Ya hiciste ejercicio hoy! Pero si quieres más, esta es una gran opción."
        elif minutos_hoy > 0:
            mensaje += "¡Vas bien! Este ejercicio te ayudará a completar los 30 minutos diarios recomendados."
        else:
            mensaje += "¡Es un buen momento para empezar! Recuerda: 30 minutos de actividad al día hacen la diferencia."
        
        dispatcher.utter_message(text=mensaje)
        
        return []


class ActionVerificarActividadDiaria(Action):
    """Verificar si el usuario ha hecho suficiente actividad física"""
    
    def name(self) -> Text:
        return "action_verificar_actividad_diaria"
    
    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        
        dias_sin_ejercicio = tracker.get_slot("dias_sin_ejercicio") or 0
        
        if dias_sin_ejercicio >= 2:
            mensaje = "Noto que llevas varios días sin hacer ejercicio.\n\n"
            mensaje += "Recuerda que la actividad física es importante para:\n"
            mensaje += "Tener más energía\n"
            mensaje += "Dormir mejor\n"
            mensaje += "Mejorar tu estado de ánimo\n"
            mensaje += "Mantenerte saludable\n\n"
            mensaje += "¿Qué te parece si hacemos algo de ejercicio hoy?"
            
            dispatcher.utter_message(text=mensaje)
        
        return []


class ActionVerificarConsumoFrutas(Action):
    """Verificar si el usuario ha consumido suficientes frutas"""
    
    def name(self) -> Text:
        return "action_verificar_consumo_frutas"
    
    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        
        frutas_hoy = tracker.get_slot("frutas_consumidas_hoy") or 0
        
        if frutas_hoy < 2:
            mensaje = "¿Has comido frutas hoy?\n\n"
            mensaje += "Las frutas son súper importantes porque:\n"
            mensaje += "Te dan energía natural\n"
            mensaje += "Tienen vitaminas que fortalecen tu sistema inmune\n"
            mensaje += "Son deliciosas y fáciles de llevar\n\n"
            mensaje += "Intenta comer al menos 2 frutas al día. ¿Qué tal una manzana o un plátano?"
            
            dispatcher.utter_message(text=mensaje)
        
        return []


class ActionMostrarProgreso(Action):
    """Mostrar un resumen del progreso del usuario"""
    
    def name(self) -> Text:
        return "action_mostrar_progreso"
    
    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        
        # Obtener información del usuario
        frutas_hoy = tracker.get_slot("frutas_consumidas_hoy") or 0
        vegetales_hoy = tracker.get_slot("vegetales_consumidos_hoy") or 0
        minutos_hoy = tracker.get_slot("minutos_ejercicio_hoy") or 0
        dias_sin_ejercicio = tracker.get_slot("dias_sin_ejercicio") or 0
        ultima_comida = tracker.get_slot("ultima_comida") or "ninguna"
        ultimo_ejercicio = tracker.get_slot("ultimo_ejercicio") or "ninguno"
        
        # Construir mensaje de progreso
        mensaje = "**Tu progreso de hoy:**\n\n"
        
        # Sección de alimentación
        mensaje += "**Alimentación:**\n"
        mensaje += f"• Frutas: {int(frutas_hoy)}/2 \n" if frutas_hoy >= 2 else f"• Frutas: {int(frutas_hoy)}/2 \n"
        mensaje += f"• Vegetales: {int(vegetales_hoy)}/2 \n" if vegetales_hoy >= 2 else f"• Vegetales: {int(vegetales_hoy)}/2 \n"
        mensaje += f"• Última comida: {ultima_comida}\n\n"
        
        # Sección de ejercicio
        mensaje += "**Actividad Física:**\n"
        mensaje += f"• Minutos hoy: {int(minutos_hoy)}/30 \n" if minutos_hoy >= 30 else f"• Minutos hoy: {int(minutos_hoy)}/30 \n"
        mensaje += f"• Último ejercicio: {ultimo_ejercicio}\n"
        
        if dias_sin_ejercicio > 0:
            mensaje += f"• Días sin ejercicio: {int(dias_sin_ejercicio)} \n\n"
        else:
            mensaje += "• ¡Excelente racha! \n\n"
        
        # Evaluación general
        if frutas_hoy >= 2 and vegetales_hoy >= 2 and minutos_hoy >= 30:
            mensaje += "¡Increíble! Estás teniendo un día perfecto en hábitos saludables."
        elif frutas_hoy >= 1 and minutos_hoy >= 15:
            mensaje += "¡Vas muy bien! Solo te falta un poco más para completar todos tus objetivos."
        else:
            mensaje += "Buen inicio. Recuerda que cada pequeño paso cuenta. ¡Sigamos mejorando juntos!"
        
        dispatcher.utter_message(text=mensaje)
        
        return []


class ActionReiniciarContadoresDiarios(Action):
    """Reiniciar contadores diarios (se llamaría cada 24 horas)"""
    
    def name(self) -> Text:
        return "action_reiniciar_contadores_diarios"
    
    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        
        dias_sin_ejercicio = tracker.get_slot("dias_sin_ejercicio") or 0
        minutos_hoy = tracker.get_slot("minutos_ejercicio_hoy") or 0
        
        # Incrementar días sin ejercicio si no hizo nada hoy
        if minutos_hoy == 0:
            dias_sin_ejercicio += 1
        
        return [
            SlotSet("frutas_consumidas_hoy", 0),
            SlotSet("vegetales_consumidos_hoy", 0),
            SlotSet("minutos_ejercicio_hoy", 0),
            SlotSet("dias_sin_ejercicio", dias_sin_ejercicio)
        ]