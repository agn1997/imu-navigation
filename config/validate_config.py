#!/usr/bin/env python3
"""
Air Navigator Configuration Validator

Simple script to validate config.json file syntax and check for common issues.
Run this script to verify your configuration before starting the application.
"""

import json
import sys
from pathlib import Path

def validate_config_file(config_path: Path = None) -> bool:
    """Validate the configuration file"""
    
    if config_path is None:
        config_path = Path(__file__).parent / "config.json"
    
    print(f"🔍 Validating configuration: {config_path}")
    
    # Check if file exists
    if not config_path.exists():
        print(f"❌ Configuration file not found: {config_path}")
        print("💡 Create config.json file in the config/ directory")
        return False
    
    # Check JSON syntax
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        print("✅ JSON syntax is valid")
    except json.JSONDecodeError as e:
        print(f"❌ Invalid JSON syntax: {e}")
        print(f"📍 Error at line {e.lineno}, column {e.colno}")
        return False
    except Exception as e:
        print(f"❌ Error reading file: {e}")
        return False
    
    # Check for common configuration issues
    issues = []
    warnings = []
    
    # Check map configuration
    if 'map' in config:
        map_config = config['map']
        
        # Check image path
        if 'image_path' in map_config:
            image_path = Path(map_config['image_path'])
            if not image_path.is_absolute():
                # Relative to config directory
                image_path = config_path.parent.parent / image_path
            
            if not image_path.exists():
                issues.append(f"Map image not found: {map_config['image_path']}")
        
        # Check reference points
        if 'reference_points' in map_config:
            ref_points = map_config['reference_points']
            for point_name in ['point_a', 'point_b']:
                if point_name in ref_points:
                    point = ref_points[point_name]
                    if not all(key in point for key in ['x', 'y']):
                        issues.append(f"Reference {point_name} missing x or y coordinate")
    
    # Check demo mode
    if 'demo_mode' in config:
        demo_config = config['demo_mode']
        
        if 'csv_path' in demo_config:
            csv_path = Path(demo_config['csv_path'])
            if not csv_path.is_absolute():
                csv_path = config_path.parent.parent / csv_path
            
            if not csv_path.exists():
                warnings.append(f"Demo CSV file not found: {demo_config['csv_path']}")
    
    # Check UI configuration
    if 'ui' in config:
        ui_config = config['ui']
        
        if 'server' in ui_config and 'port' in ui_config['server']:
            port = ui_config['server']['port']
            if not isinstance(port, int) or port < 1024 or port > 65535:
                issues.append(f"Invalid port number: {port} (should be 1024-65535)")
    
    # Report results
    if issues:
        print(f"\n❌ Found {len(issues)} configuration issues:")
        for issue in issues:
            print(f"   • {issue}")
    
    if warnings:
        print(f"\n⚠️  Found {len(warnings)} warnings:")
        for warning in warnings:
            print(f"   • {warning}")
    
    if not issues and not warnings:
        print("✅ Configuration looks good!")
        return True
    elif not issues:
        print("✅ Configuration is valid (with warnings)")
        return True
    else:
        print(f"\n❌ Configuration has {len(issues)} issues that should be fixed")
        return False

def main():
    """Main validation function"""
    print("🔧 Air Navigator Configuration Validator")
    print("=" * 40)
    
    # Allow custom config path as argument
    config_path = None
    if len(sys.argv) > 1:
        config_path = Path(sys.argv[1])
    
    valid = validate_config_file(config_path)
    
    if valid:
        print("\n🎉 Configuration validation passed!")
        return 0
    else:
        print("\n💡 Please fix the issues above and run validation again")
        return 1

if __name__ == "__main__":
    sys.exit(main())
