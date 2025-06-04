from typing import List, Dict, Any, Optional, Tuple
import time
import re

class PravusAgent:
    def __init__(self, retriever, llm, tools: Dict[str, Any]):
        self.retriever = retriever
        self.llm = llm
        self.tools = tools
        self.memory = []

    def detect_device_type(self, user_input: str) -> Dict:
        """Detect device type and extract relevant information"""
        print(f"🔍 DETECT_DEVICE_TYPE: Starting detection for: '{user_input}'")
        lower_msg = user_input.lower()
        
        # Device type patterns
        device_patterns = {
            'washing_machine': {
                'terms': ['washing machine', 'washer', 'laundry machine', 'wash machine', 'machine'],
                'problems': ['not starting', 'not spinning', 'not draining', 'leaking', 'making noise', 
                           'vibrating', 'beep beep', 'beeping', 'smells bad', 'not completing cycle'],
                'components': ['drum', 'door', 'filter', 'hose', 'seal', 'agitator', 'control panel'],
                'maintenance': ['clean', 'cleaning', 'maintenance', 'descale', 'unclog', 'replace filter'],
                'usage': ['how to use', 'settings', 'cycle selection', 'temperature', 'water level']
            },
            'refrigerator': {
                'terms': ['refrigerator', 'fridge', 'freezer', 'ice maker'],
                'problems': ['not cooling', 'too warm', 'ice not making', 'water leaking', 'strange noise'],
                'components': ['compressor', 'thermostat', 'door seal', 'ice maker', 'water filter'],
                'maintenance': ['defrost', 'clean coils', 'replace filter', 'clean interior'],
                'usage': ['temperature setting', 'ice making', 'water dispenser', 'humidity control']
            },
            'dishwasher': {
                'terms': ['dishwasher', 'dish washer'],
                'problems': ['not cleaning', 'not draining', 'spots on dishes', 'strange smell'],
                'components': ['spray arm', 'filter', 'door seal', 'heating element'],
                'maintenance': ['clean filter', 'descale', 'rinse aid', 'detergent'],
                'usage': ['loading dishes', 'cycle selection', 'rinse aid', 'detergent amount']
            },
            'microwave': {
                'terms': ['microwave', 'microwave oven'],
                'problems': ['not heating', 'sparking', 'turntable not turning', 'display not working'],
                'components': ['magnetron', 'turntable', 'door seal', 'control panel'],
                'maintenance': ['clean interior', 'clean turntable', 'check door seal'],
                'usage': ['power levels', 'timing', 'defrosting', 'sensor cooking']
            }
        }
        
        detected_device = None
        detected_category = None
        detected_details = {}
        
        print(f"🔍 DETECT_DEVICE_TYPE: Checking against {len(device_patterns)} device types")
        
        # Check each device type
        for device_type, patterns in device_patterns.items():
            print(f"  📱 Checking {device_type}...")
            
            # Check direct device terms
            matching_terms = [term for term in patterns['terms'] if term in lower_msg]
            if matching_terms:
                detected_device = device_type
                print(f"  ✅ Device detected via terms: {matching_terms}")
                break
            
            # Check context terms (problems, components, etc.)
            all_context_terms = patterns['problems'] + patterns['components'] + patterns['maintenance'] + patterns['usage']
            matching_context = [term for term in all_context_terms if term in lower_msg]
            if matching_context:
                detected_device = device_type
                print(f"  ✅ Device detected via context: {matching_context}")
                break
        
        if not detected_device:
            print(f"  ❌ No device type detected")
        
        # Categorize query type
        if detected_device:
            patterns = device_patterns[detected_device]
            print(f"🔍 DETECT_DEVICE_TYPE: Categorizing query for {detected_device}")
            
            problem_matches = [term for term in patterns['problems'] if term in lower_msg]
            maintenance_matches = [term for term in patterns['maintenance'] if term in lower_msg]
            usage_matches = [term for term in patterns['usage'] if term in lower_msg]
            component_matches = [term for term in patterns['components'] if term in lower_msg]
            
            if problem_matches:
                detected_category = 'troubleshooting'
                detected_details['issues'] = problem_matches
                print(f"  🚨 Category: troubleshooting (problems: {problem_matches})")
            elif maintenance_matches:
                detected_category = 'maintenance'
                detected_details['maintenance_type'] = maintenance_matches
                print(f"  🔧 Category: maintenance (tasks: {maintenance_matches})")
            elif usage_matches:
                detected_category = 'usage'
                detected_details['usage_type'] = usage_matches
                print(f"  📖 Category: usage (topics: {usage_matches})")
            else:
                detected_category = 'general'
                print(f"  📋 Category: general")
            
            detected_details['components'] = component_matches
            if component_matches:
                print(f"  🔩 Components mentioned: {component_matches}")
        
        result = {
            'device_type': detected_device,
            'category': detected_category,
            'details': detected_details
        }
        
        print(f"🔍 DETECT_DEVICE_TYPE: Final result: {result}")
        return result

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

    def enhance_context(self, user_input: str, context: Dict, monitor_state: Dict) -> Dict:
        """Enhance context with conversation history and entity extraction"""
        enhanced_context = context.copy()
        
        # Extract entities (brands, models, numbers, etc.)
        entities = self.extract_entities(user_input)
        enhanced_context.update(entities)
        
        # Track conversation flow
        conversation = enhanced_context.get('conversation', [])
        if conversation:
            # Look for references to previous queries
            last_query = conversation[-1] if conversation else {}
            
            # Handle follow-up questions
            if any(ref in user_input.lower() for ref in ['that', 'this', 'it', 'same', 'also']):
                enhanced_context['is_followup'] = True
                enhanced_context['previous_device'] = last_query.get('device_type')
                enhanced_context['previous_category'] = last_query.get('category')
        
        # Persist device context across conversation
        if monitor_state.get('device_type'):
            enhanced_context['current_device'] = monitor_state['device_type']
        elif enhanced_context.get('previous_device') and enhanced_context.get('is_followup'):
            enhanced_context['current_device'] = enhanced_context['previous_device']
        
        return enhanced_context
    
    def extract_entities(self, user_input: str) -> Dict:
        """Extract entities like brands, models, error codes, etc."""
        entities = {}
        lower_msg = user_input.lower()
        
        # Common appliance brands
        brands = ['samsung', 'lg', 'whirlpool', 'ge', 'maytag', 'bosch', 'kenmore', 
                 'electrolux', 'frigidaire', 'haier', 'siemens', 'miele']
        
        # Error code patterns
        error_pattern = r'\b[A-Z]{1,3}\d{1,3}\b|\b\d{1,3}[A-Z]{1,3}\b'
        
        # Extract brand
        for brand in brands:
            if brand in lower_msg:
                entities['brand'] = brand.title()
                break
        
        # Extract error codes
        error_codes = re.findall(error_pattern, user_input.upper())
        if error_codes:
            entities['error_codes'] = error_codes
        
        # Extract model patterns (simplified)
        model_pattern = r'\bmodel\s+([A-Z0-9\-]{3,})\b'
        models = re.findall(model_pattern, user_input.upper())
        if models:
            entities['model'] = models[0]
        
        return entities

    def monitor(self, user_input: str, context: Dict) -> Dict:
        print(f"\n📊 MONITOR: Analyzing input: '{user_input}'")
        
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
        
        print(f"📊 MONITOR: Checking greeting patterns...")
        # Detect greeting patterns
        greeting_pattern = r'\b(?:hello|hi|hey|greetings)\b'
        if re.search(greeting_pattern, lower_msg, re.IGNORECASE):
            intent = 'greet'
            print(f"📊 MONITOR: ✅ Detected greeting intent")
        # Detect help/capability questions
        elif any(help_query in lower_msg for help_query in ['what can you do', 'what can you help with', 'how can you help']):
            intent = 'help'
            print(f"📊 MONITOR: ✅ Detected help intent")
        # Everything else is treated as a device query - be permissive!
        else:
            intent = 'query'
            print(f"📊 MONITOR: ✅ Detected query intent")
            
            print(f"📊 MONITOR: Checking washing machine terms...")
            # Detect if it's washing machine related
            matching_terms = [term for term in washing_machine_terms if term in lower_msg]
            if matching_terms:
                device_type = 'washing_machine'
                print(f"📊 MONITOR: ✅ Washing machine detected via terms: {matching_terms}")
            else:
                # Or infer from context even without explicit mention
                all_problem_terms = washing_machine_problems + washing_machine_maintenance + washing_machine_usage
                matching_problems = [problem for problem in all_problem_terms if problem in lower_msg]
                if matching_problems:
                    device_type = 'washing_machine'  # Likely washing machine related
                    print(f"📊 MONITOR: ✅ Washing machine detected via context: {matching_problems}")
                else:
                    print(f"📊 MONITOR: ❌ No washing machine detection")
            
            # Categorize the type of washing machine query
            if device_type == 'washing_machine':
                print(f"📊 MONITOR: Categorizing washing machine query...")
                problem_matches = [problem for problem in washing_machine_problems if problem in lower_msg]
                maintenance_matches = [maintenance for maintenance in washing_machine_maintenance if maintenance in lower_msg]
                usage_matches = [usage for usage in washing_machine_usage if usage in lower_msg]
                
                if problem_matches:
                    query_category = 'troubleshooting'
                    print(f"📊 MONITOR: ✅ Categorized as troubleshooting: {problem_matches}")
                elif maintenance_matches:
                    query_category = 'maintenance'
                    print(f"📊 MONITOR: ✅ Categorized as maintenance: {maintenance_matches}")
                elif usage_matches:
                    query_category = 'usage'
                    print(f"📊 MONITOR: ✅ Categorized as usage: {usage_matches}")
                else:
                    query_category = 'general'
                    print(f"📊 MONITOR: ✅ Categorized as general")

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
            print(f"📊 MONITOR: Extracting detailed washing machine info...")
            washing_machine_details = self.extract_washing_machine_details(user_input)

        result = {
            'intent': intent,
            'device_type': device_type,
            'query_category': query_category,
            'washing_machine_details': washing_machine_details,
            'missing_info': missing_info,
            'user_input': user_input
        }
        
        print(f"📊 MONITOR: Final result: {result}")
        return result

    def critic(self, monitor_state: Dict, context: Dict) -> Tuple[str, bool, float]:
        """Evaluate query quality and determine confidence score"""
        print(f"\n🎯 CRITIC: Evaluating query quality...")
        print(f"🎯 CRITIC: Monitor state: {monitor_state}")
        
        # Calculate confidence score based on multiple factors
        confidence_score = 0.0
        critique_message = ""
        needs_revision = False
        
        if monitor_state['intent'] == 'query':
            device_type = monitor_state.get('device_type')
            query_category = monitor_state.get('query_category')
            
            print(f"🎯 CRITIC: Processing query intent...")
            print(f"🎯 CRITIC: Device type: {device_type}, Category: {query_category}")
            
            # Base confidence from device detection
            if device_type:
                confidence_score += 0.4
                critique_message = f"Device detected: {device_type}"
                print(f"🎯 CRITIC: +0.4 for device detection: {device_type}")
                
                if query_category:
                    confidence_score += 0.3
                    critique_message += f", Category: {query_category}"
                    print(f"🎯 CRITIC: +0.3 for category: {query_category}")
            else:
                confidence_score += 0.1
                critique_message = "Generic device query"
                print(f"🎯 CRITIC: +0.1 for generic query")
            
            # Boost confidence for specific details
            details = monitor_state.get('device_details', {}) or monitor_state.get('washing_machine_details', {})
            if details:
                print(f"🎯 CRITIC: Found device details: {details}")
                if details.get('issues'):
                    confidence_score += 0.2
                    print(f"🎯 CRITIC: +0.2 for specific issues")
                if details.get('components'):
                    confidence_score += 0.1
                    print(f"🎯 CRITIC: +0.1 for component mentions")
                if details.get('error_codes'):
                    confidence_score += 0.3
                    print(f"🎯 CRITIC: +0.3 for error codes")
            
            # Context enhancement
            context_bonus = 0
            if context.get('brand'):
                confidence_score += 0.1
                context_bonus += 0.1
            if context.get('model'):
                confidence_score += 0.1
                context_bonus += 0.1
            if context.get('error_codes'):
                confidence_score += 0.2
                context_bonus += 0.2
            if context_bonus > 0:
                print(f"🎯 CRITIC: +{context_bonus} for context info")
            
            # Check for ambiguity
            vague_patterns = ['it', 'this', 'that', 'stuff', 'thing', 'something']
            words = monitor_state['user_input'].lower().split()
            
            if len(words) <= 3 and any(vague in words for vague in vague_patterns):
                if not context.get('is_followup'):  # Allow vague terms in follow-ups
                    print(f"🎯 CRITIC: ⚠️ Vague query detected: {words}")
                    confidence_score *= 0.3
                    needs_revision = True
                    critique_message = "Query too vague without context"
                else:
                    print(f"🎯 CRITIC: Vague terms allowed in follow-up")
            
            # Urgent queries get processed regardless of completeness
            severity = details.get('severity') if details else 'normal'
            if severity in ['urgent', 'high'] and confidence_score >= 0.3:
                print(f"🎯 CRITIC: 🚨 Urgent/high priority issue detected, overriding revision need")
                needs_revision = False
                critique_message += " - Urgent issue, proceeding"
            
            # Final confidence check
            if confidence_score < 0.3 and not needs_revision:
                print(f"🎯 CRITIC: ⚠️ Low confidence score: {confidence_score}")
                needs_revision = True
                critique_message = "Low confidence in query understanding"
                
        else:
            # Greet/Help intents have full confidence
            confidence_score = 1.0
            critique_message = f"Clear {monitor_state['intent']} intent"
            print(f"🎯 CRITIC: Full confidence for {monitor_state['intent']} intent")
        
        result = (critique_message, needs_revision, confidence_score)
        print(f"🎯 CRITIC: Final assessment: {result}")
        return result

    def planner(self, monitor_state: Dict, critique: Tuple[str, bool, float], context: Dict) -> List[Dict]:
        print(f"\n📋 PLANNER: Creating execution plan...")
        
        steps = []
        critique_message, needs_revision, confidence_score = critique
        
        print(f"📋 PLANNER: Critique: {critique_message}")
        print(f"📋 PLANNER: Needs revision: {needs_revision}")
        print(f"📋 PLANNER: Confidence: {confidence_score}")
        
        if monitor_state['intent'] == 'greet':
            steps.append({'tool': 'greet', 'args': {}})
            print(f"📋 PLANNER: Added greet step")
        elif monitor_state['intent'] == 'help':
            steps.append({'tool': 'help', 'args': {}})
            print(f"📋 PLANNER: Added help step")
        elif needs_revision:  # needs_revision - only for truly problematic queries
            steps.append({'tool': 'clarify', 'args': {}})
            context['awaiting_clarification'] = True
            print(f"📋 PLANNER: Added clarify step due to revision need")
        else:
            print(f"📋 PLANNER: Creating device query plan...")
            # For any device query, always try to help by retrieving and generating
            # Add device-specific context for better retrieval
            query_args = {
                'query': monitor_state['user_input'], 
                'context': context,
                'confidence_score': confidence_score
            }
            
            generate_args = {
                'question': monitor_state['user_input'], 
                'context': context,
                'confidence_score': confidence_score
            }
            
            # Add device-specific context
            device_type = monitor_state.get('device_type')
            if device_type:
                print(f"📋 PLANNER: Adding device-specific context for {device_type}")
                query_args['device_type'] = device_type
                query_args['query_category'] = monitor_state.get('query_category')
                generate_args['device_type'] = device_type
                generate_args['query_category'] = monitor_state.get('query_category')
                
                # Add detailed device context
                details_key = 'device_details' if device_type != 'washing_machine' else 'washing_machine_details'
                device_details = monitor_state.get(details_key, {})
                if device_details:
                    print(f"📋 PLANNER: Adding device details: {device_details}")
                    query_args['device_details'] = device_details
                    generate_args['device_details'] = device_details
                    
                    # Set priority based on severity and issues
                    severity = device_details.get('severity', 'normal')
                    if severity == 'urgent':
                        query_args['priority'] = 'urgent'
                        generate_args['priority'] = 'urgent'
                        print(f"📋 PLANNER: Set URGENT priority")
                    elif severity == 'high':
                        query_args['priority'] = 'high'
                        generate_args['priority'] = 'high'
                        print(f"📋 PLANNER: Set HIGH priority")
                
                # For troubleshooting, prioritize problem-solving docs
                if monitor_state.get('query_category') == 'troubleshooting':
                    query_args['priority'] = query_args.get('priority', 'troubleshooting')
                    generate_args['priority'] = generate_args.get('priority', 'troubleshooting')
                    print(f"📋 PLANNER: Set troubleshooting priority")
            
            steps.append({'tool': 'retrieve', 'args': query_args})
            steps.append({'tool': 'generate', 'args': generate_args})
            context['awaiting_clarification'] = False
            print(f"📋 PLANNER: Added retrieve and generate steps")
            
        print(f"📋 PLANNER: Final plan: {len(steps)} steps")
        return steps

    def act(self, user_input: str, context: Dict) -> Dict:
        print(f"\n🚀 ACT: Starting to process user input: '{user_input}'")
        
        # Use only the conversation from the context (per user)
        conversation = context.get('conversation', [])
        # Optionally, keep only the last N turns
        conversation = conversation[-10:]
        print(f"📝 ACT: Loaded {len(conversation)} conversation turns")

        print(f"📊 ACT: Calling monitor...")
        monitor_state = self.monitor(user_input, context)
        print(f"📊 ACT: Monitor result: {monitor_state}")
        
        # Enhanced device detection using the new system
        print(f"🔍 ACT: Running enhanced device detection...")
        device_info = self.detect_device_type(user_input)
        if device_info['device_type']:
            print(f"🔍 ACT: Overriding monitor with enhanced detection results")
            monitor_state['device_type'] = device_info['device_type']
            monitor_state['query_category'] = device_info['category']
            monitor_state['device_details'] = device_info['details']
        else:
            print(f"🔍 ACT: No device detected by enhanced system, keeping monitor results")
        
        # Enhance context with entities and conversation tracking
        print(f"🔧 ACT: Enhancing context...")
        enhanced_context = self.enhance_context(user_input, context, monitor_state)
        print(f"🔧 ACT: Enhanced context keys: {list(enhanced_context.keys())}")
        
        print(f"🎯 ACT: Running critic...")
        critique = self.critic(monitor_state, enhanced_context)
        print(f"🎯 ACT: Critique result: {critique}")
        
        print(f"📋 ACT: Running planner...")
        steps = self.planner(monitor_state, critique, enhanced_context)
        print(f"📋 ACT: Planned steps: {steps}")

        response = None
        sources = []
        intermediate = {}

        print(f"🛠️ ACT: Executing {len(steps)} planned steps...")
        try:
            for i, step in enumerate(steps):
                tool = step['tool']
                args = step['args']
                print(f"  🔧 Step {i+1}: Executing tool '{tool}'")
                
                if tool == 'greet':
                    response = self.tools['greet'](enhanced_context)
                    print(f"  ✅ Greet tool returned: {response[:50]}...")
                elif tool == 'help':
                    response = self.tools['help'](enhanced_context)
                    print(f"  ✅ Help tool returned: {response[:50]}...")
                elif tool == 'clarify':
                    response = self.tools['clarify'](enhanced_context)
                    print(f"  ✅ Clarify tool returned: {response}")
                    break
                elif tool == 'retrieve':
                    print(f"  🔍 Retrieve args: query='{args['query']}', context keys={list(args['context'].keys())}")
                    docs, active_manuals, matching_manuals, brand, model = self.tools['retrieve'](args['query'], args['context'])
                    intermediate['docs'] = docs
                    sources = [getattr(doc, 'metadata', {}) for doc in docs]
                    print(f"  ✅ Retrieved {len(docs)} documents, {len(sources)} sources")
                elif tool == 'generate':
                    docs = intermediate.get('docs', [])
                    print(f"  💭 Generate with {len(docs)} docs for question: '{args['question']}'")
                    response = self.tools['generate'](args['question'], docs, enhanced_context)
                    print(f"  ✅ Generate tool returned: {response[:100] if response else 'None'}...")
                elif tool == 'translate':
                    print(f"  🌐 Translating response...")
                    response = self.tools['translate'](response, enhanced_context)
                    print(f"  ✅ Translate tool returned: {response[:50] if response else 'None'}...")
                    
        except Exception as e:
            print(f"❌ ACT: Error executing tool '{tool}': {str(e)}")
            response = "I encountered an error while processing your request. Please try again."

        if not response:
            print(f"⚠️ ACT: No response generated, using fallback")
            response = "Sorry, I couldn't generate a response. Please try rephrasing your question."

        # Append the new turn to the user's conversation with enhanced metadata
        conversation_entry = {
            'user': user_input, 
            'response': response, 
            'sources': sources,
            'device_type': monitor_state.get('device_type'),
            'category': monitor_state.get('query_category'),
            'confidence': critique[2] if len(critique) > 2 else 0.0,
            'timestamp': time.time()
        }
        conversation.append(conversation_entry)
        print(f"💾 ACT: Added conversation entry, total turns: {len(conversation)}")

        final_result = {
            'response': response,
            'sources': sources,
            'timestamp': time.time(),
            'awaiting_clarification': enhanced_context.get('awaiting_clarification', False),
            'monitor': monitor_state,
            'critique': critique[0],
            'confidence': critique[2] if len(critique) > 2 else 0.0,
            'device_type': monitor_state.get('device_type'),
            'query_category': monitor_state.get('query_category'),
            'conversation': conversation[-10:]  # Return recent conversation
        }
        
        print(f"🎉 ACT: Final response: '{response}'")
        print(f"🎉 ACT: Confidence: {final_result['confidence']:.2f}")
        print(f"🎉 ACT: Device type: {final_result['device_type']}")
        print(f"🎉 ACT: Query category: {final_result['query_category']}")
        
        return final_result