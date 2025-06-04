from typing import List, Dict, Any, Optional, Tuple
import time
import re

class PravusAgent:
    def __init__(self, retriever, llm, tools: Dict[str, Any]):
        self.retriever = retriever
        self.llm = llm
        self.tools = tools
        self.memory = []

    def extract_washing_machine_details(self, user_input: str) -> Dict:
        """Extract specific washing machine components, issues, and context from user input"""
        lower_msg = user_input.lower()
        
        # Washing machine components
        components = {
            'drum': ['drum', 'tub', 'basket'],
            'door': ['door', 'lid', 'hatch'],
            'filter': ['filter', 'lint trap', 'drain filter'],
            'hose': ['hose', 'drain hose', 'inlet hose', 'water hose'],
            'seal': ['seal', 'door seal', 'gasket', 'rubber seal'],
            'agitator': ['agitator', 'impeller'],
            'control_panel': ['control panel', 'display', 'buttons', 'knobs'],
            'pump': ['pump', 'drain pump', 'water pump']
        }
        
        # Common issues/symptoms
        issues = {
            'not_starting': ['not starting', 'won\'t start', 'not turning on'],
            'not_spinning': ['not spinning', 'won\'t spin', 'no spin'],
            'not_draining': ['not draining', 'won\'t drain', 'water remains'],
            'leaking': ['leaking', 'water on floor', 'puddle'],
            'noise': ['noise', 'loud', 'grinding', 'banging', 'squeaking'],
            'vibration': ['vibrating', 'shaking', 'moving'],
            'door_issues': ['door won\'t open', 'door stuck', 'lid won\'t close'],
            'water_issues': ['no water', 'too much water', 'overflowing'],
            'cleaning_issues': ['not cleaning', 'clothes dirty', 'soap residue'],
            'odor': ['smells', 'odor', 'musty', 'mold', 'mildew']
        }
        
        # Cycle types
        cycles = {
            'normal': ['normal', 'regular', 'cotton'],
            'delicate': ['delicate', 'gentle', 'hand wash'],
            'heavy_duty': ['heavy duty', 'heavy', 'bulky'],
            'quick': ['quick', 'fast', 'express'],
            'rinse': ['rinse', 'extra rinse'],
            'spin': ['spin', 'final spin', 'spin only']
        }
        
        detected = {
            'components': [],
            'issues': [],
            'cycles': [],
            'severity': 'normal'
        }
        
        # Detect components
        for component, terms in components.items():
            if any(term in lower_msg for term in terms):
                detected['components'].append(component)
        
        # Detect issues
        for issue, terms in issues.items():
            if any(term in lower_msg for term in terms):
                detected['issues'].append(issue)
        
        # Detect cycles
        for cycle, terms in cycles.items():
            if any(term in lower_msg for term in terms):
                detected['cycles'].append(cycle)
        
        # Determine severity
        urgent_keywords = ['broken', 'emergency', 'urgent', 'help', 'immediately', 'flooded']
        if any(keyword in lower_msg for keyword in urgent_keywords):
            detected['severity'] = 'urgent'
        elif detected['issues']:
            detected['severity'] = 'high'
        
        return detected

    def monitor(self, user_input: str, context: Dict) -> Dict:
        # Extract facts, intent, missing info, etc.
        lower_msg = user_input.lower()
        intent = None
        device_type = None
        query_category = None
        
        # Washing machine related terms and categories
        washing_machine_terms = [
            'washing machine', 'washer', 'laundry machine', 'wash machine',
            'front load', 'top load', 'agitator', 'drum', 'spin cycle',
            'rinse cycle', 'wash cycle', 'delicate cycle', 'heavy duty',
            'quick wash', 'pre-wash', 'fabric softener', 'detergent',
            'lint filter', 'door seal', 'water inlet', 'drain hose',
            'control panel', 'display', 'timer', 'load size', 'machine'
        ]
        
        # Problem/troubleshooting terms
        washing_machine_problems = [
            'not starting', 'won\'t start', 'not turning on', 'no power',
            'not spinning', 'not draining', 'water not filling', 'overflowing',
            'making noise', 'vibrating', 'shaking', 'loud noise', 'grinding',
            'not washing', 'clothes dirty', 'soap residue', 'stains remain',
            'door won\'t open', 'door stuck', 'lid won\'t close', 'leaking',
            'water on floor', 'error code', 'flashing lights', 'beeping',
            'smells bad', 'musty odor', 'mold', 'mildew', 'not completing cycle',
            'beep beep', 'beep sounds', 'making beep', 'sounds', 'noise'
        ]
        
        # Maintenance/care terms
        washing_machine_maintenance = [
            'clean', 'cleaning', 'maintenance', 'care', 'service',
            'descale', 'unclog', 'replace filter', 'clean drum',
            'clean door seal', 'monthly cleaning', 'self clean',
            'how to maintain', 'prevent problems', 'extend life'
        ]
        
        # Usage/operation terms
        washing_machine_usage = [
            'how to use', 'how to operate', 'settings', 'temperature',
            'water level', 'cycle selection', 'load clothes', 'add detergent',
            'fabric care', 'wash different fabrics', 'delicate items',
            'heavy items', 'bulky items', 'first time use', 'setup'
        ]
        
        # Detect greeting patterns
        greeting_pattern = r'\b(?:hello|hi|hey|greetings)\b'
        if re.search(greeting_pattern, lower_msg, re.IGNORECASE):
            intent = 'greet'
            print(f"DEBUG - Detected greeting intent")
        # Detect help/capability questions
        elif any(help_query in lower_msg for help_query in ['what can you do', 'what can you help with', 'how can you help']):
            intent = 'help'
            print(f"DEBUG - Detected help intent")
        # Everything else is treated as a device query - be permissive!
        else:
            intent = 'query'
            print(f"DEBUG - Detected query intent")
            
            # Detect if it's washing machine related
            if any(term in lower_msg for term in washing_machine_terms):
                device_type = 'washing_machine'
                print(f"DEBUG - Detected washing machine via direct terms: {[term for term in washing_machine_terms if term in lower_msg]}")
            # Or infer from context even without explicit mention
            elif any(problem in lower_msg for problem in washing_machine_problems + washing_machine_maintenance + washing_machine_usage):
                device_type = 'washing_machine'  # Likely washing machine related
                print(f"DEBUG - Detected washing machine via problems/usage: {[problem for problem in washing_machine_problems + washing_machine_maintenance + washing_machine_usage if problem in lower_msg]}")
            else:
                print(f"DEBUG - No washing machine detection for: '{lower_msg}'")
            
            # Categorize the type of washing machine query
            if device_type == 'washing_machine':
                if any(problem in lower_msg for problem in washing_machine_problems):
                    query_category = 'troubleshooting'
                    print(f"DEBUG - Categorized as troubleshooting: {[problem for problem in washing_machine_problems if problem in lower_msg]}")
                elif any(maintenance in lower_msg for maintenance in washing_machine_maintenance):
                    query_category = 'maintenance'
                    print(f"DEBUG - Categorized as maintenance")
                elif any(usage in lower_msg for usage in washing_machine_usage):
                    query_category = 'usage'
                    print(f"DEBUG - Categorized as usage")
                else:
                    query_category = 'general'
                    print(f"DEBUG - Categorized as general")

        # For electronic manual chatbot, missing brand/model shouldn't block queries
        # The system can work with available manuals and ask for specifics only if needed
        missing_info = []
        # Only flag as missing if context specifically indicates we need them and don't have them
        if context.get('require_brand', False) and not context.get('brand'):
            missing_info.append('brand')
        if context.get('require_model', False) and not context.get('model'):
            missing_info.append('model')

        # Extract detailed washing machine information if detected
        washing_machine_details = None
        if device_type == 'washing_machine':
            washing_machine_details = self.extract_washing_machine_details(user_input)

        return {
            'intent': intent,
            'device_type': device_type,
            'query_category': query_category,
            'washing_machine_details': washing_machine_details,
            'missing_info': missing_info,
            'user_input': user_input
        }

    def critic(self, monitor_state: Dict, context: Dict) -> Tuple[str, bool]:
        # Evaluate if info is missing or plan is valid
        
        # For an electronic manual chatbot, be permissive with device queries
        if monitor_state['intent'] == 'query':
            # Special handling for washing machine queries
            if monitor_state.get('device_type') == 'washing_machine':
                query_category = monitor_state.get('query_category')
                
                # Troubleshooting queries are high priority - always proceed
                if query_category == 'troubleshooting':
                    return "Washing machine troubleshooting query - high priority", False
                
                # Usage and maintenance queries are also straightforward
                elif query_category in ['usage', 'maintenance']:
                    return f"Washing machine {query_category} query ready", False
                
                # General washing machine queries
                elif query_category == 'general':
                    return "General washing machine query ready", False
            
            # For non-washing machine queries, check if too vague
            else:
                # Only require clarification for truly vague queries
                vague_patterns = [
                    'it', 'this', 'that', 'stuff', 'thing', 'something'
                ]
                user_input_lower = monitor_state['user_input'].lower()
                
                # Check if query is too vague (just pronouns without context)
                words = user_input_lower.split()
                if len(words) <= 3 and any(vague in words for vague in vague_patterns):
                    return "Query too vague, needs clarification", True
            
            # Check for explicitly flagged missing critical info
            if monitor_state['missing_info'] and context.get('strict_requirements', False):
                return f"Missing required info: {', '.join(monitor_state['missing_info'])}", True
            
            # Otherwise, proceed with the query - let the retrieve/generate handle specifics
            return "Device query ready to process", False
                
        if 'ambiguous' in monitor_state:  # e.g., detected by monitor
            return "Ambiguous query", True
        
        # Add more checks as needed
        return "Ready to proceed", False

    def planner(self, monitor_state: Dict, critique: Tuple[str, bool], context: Dict) -> List[Dict]:
        steps = []
        
        if monitor_state['intent'] == 'greet':
            steps.append({'tool': 'greet', 'args': {}})
        elif monitor_state['intent'] == 'help':
            steps.append({'tool': 'help', 'args': {}})
        elif critique[1]:  # needs_revision - only for truly problematic queries
            steps.append({'tool': 'clarify', 'args': {}})
            context['awaiting_clarification'] = True
        else:
            # For any device query, always try to help by retrieving and generating
            # Add washing machine specific context for better retrieval
            query_args = {
                'query': monitor_state['user_input'], 
                'context': context
            }
            
            generate_args = {
                'question': monitor_state['user_input'], 
                'context': context
            }
            
            # Add washing machine specific context
            if monitor_state.get('device_type') == 'washing_machine':
                query_args['device_type'] = 'washing_machine'
                query_args['query_category'] = monitor_state.get('query_category')
                generate_args['device_type'] = 'washing_machine'
                generate_args['query_category'] = monitor_state.get('query_category')
                
                # Add detailed washing machine context
                wm_details = monitor_state.get('washing_machine_details', {})
                if wm_details:
                    query_args['washing_machine_details'] = wm_details
                    generate_args['washing_machine_details'] = wm_details
                    
                    # Set priority based on severity and issues
                    if wm_details.get('severity') == 'urgent':
                        query_args['priority'] = 'urgent'
                        generate_args['priority'] = 'urgent'
                    elif wm_details.get('severity') == 'high':
                        query_args['priority'] = 'high'
                        generate_args['priority'] = 'high'
                
                # For troubleshooting, prioritize problem-solving docs
                if monitor_state.get('query_category') == 'troubleshooting':
                    query_args['priority'] = query_args.get('priority', 'troubleshooting')
                    generate_args['priority'] = generate_args.get('priority', 'troubleshooting')
            
            steps.append({'tool': 'retrieve', 'args': query_args})
            steps.append({'tool': 'generate', 'args': generate_args})
            context['awaiting_clarification'] = False
            
        return steps

    def act(self, user_input: str, context: Dict) -> Dict:
        # Use only the conversation from the context (per user)
        conversation = context.get('conversation', [])
        # Optionally, keep only the last N turns
        conversation = conversation[-10:]

        monitor_state = self.monitor(user_input, context)
        critique = self.critic(monitor_state, context)
        steps = self.planner(monitor_state, critique, context)

        # Debug information
        print(f"DEBUG - User input: {user_input}")
        print(f"DEBUG - Monitor state: {monitor_state}")
        print(f"DEBUG - Critique: {critique}")
        print(f"DEBUG - Planned steps: {steps}")

        response = None
        sources = []
        intermediate = {}

        for step in steps:
            tool = step['tool']
            args = step['args']
            print(f"DEBUG - Executing tool: {tool}")
            if tool == 'greet':
                response = self.tools['greet'](context)
            elif tool == 'help':
                response = self.tools['help'](context)
            elif tool == 'clarify':
                response = self.tools['clarify'](context)
                break
            elif tool == 'retrieve':
                docs, active_manuals, matching_manuals, brand, model = self.tools['retrieve'](args['query'], args['context'])
                intermediate['docs'] = docs
                sources = [getattr(doc, 'metadata', {}) for doc in docs]
            elif tool == 'generate':
                docs = intermediate.get('docs', [])
                response = self.tools['generate'](args['question'], docs, context)
            elif tool == 'translate':
                response = self.tools['translate'](response, context)

        if not response:
            response = "Sorry, I couldn't generate a response. Please try rephrasing your question."

        # Append the new turn to the user's conversation only
        conversation.append({'user': user_input, 'response': response, 'sources': sources})

        print(f"DEBUG - Final response: {response}")

        return {
            'response': response,
            'sources': sources,
            'timestamp': time.time(),
            'awaiting_clarification': context.get('awaiting_clarification', False),
            'monitor': monitor_state,
            'critique': critique[0],
            'conversation': self.memory[-10:]
        }

        # # 5. Search for relevant context
        # context_docs = doc_processor.similarity_search(
        #     query=user_input,
        #     brand=brand,
        #     model=model,
        #     k=4,
        #     include_deleted=False
        # )

        # # 6. No relevant context found
        # if not context_docs:
        #     if brand or model:
        #         return {
        #             'response': (
        #                 f"I couldn't find relevant information about that in the "
        #                 f"{brand or ''} {model or ''} manual. Could you rephrase your question?"
        #             ),
        #             'sources': [],
        #             'timestamp': time.time()
        #         }
        #     else:
        #         manuals_list = "\n".join([
        #             f"- {m.get('brand', 'Unknown')} {m.get('model', 'Unknown')}"
        #             for m in active_manuals
        #         ])
        #         return {
        #             'response': (
        #                 "I couldn't find relevant information about that. "
        #                 f"I have these manuals available:\n\n{manuals_list}\n\n"
        #                 "Please specify which manual you'd like to learn about."
        #             ),
        #             'sources': [],
        #             'timestamp': time.time()
        #         }

        # # 7. Organize context and generate LLM response
        # response_data = llm_service.generate_response(
        #     question=user_input,
        #     context_docs=context_docs,
        #     brand=brand,
        #     model=model,
        #     use_fallback=False
        # )

        # # 8. Translate response if needed
        # if response_language != 'en':
        #     try:
        #         response_data['response'] = translator.translate(
        #             response_data['response'],
        #             dest=response_language
        #         ).text
        #     except Exception as e:
        #         print(f"Translation error: {str(e)}")

        # response_data['timestamp'] = time.time()
        # return response_data