"""
Setup:
1. Install UV
2. uv venv
3. uv pip install boto3 python-dotenv
4. make a .ENV with these keys:

Requires: boto3, python-dotenv

AWS_ACCESS_KEY_ID=''
AWS_SECRET_ACCESS_KEY=''
AWS_REGION='us-west-2'
MINECRAFT_INSTANCE_ID='i-xxxxxxxxxxxxxxxxx'

To Run:
# To Start the instance:
python your_script_name.py start

# To Stop the instance:
python your_script_name.py stop

"""

import boto3
import sys
import os
from dotenv import load_dotenv

# Load environment variables from the .env file
load_dotenv()

# --- Configuration (Read from environment variables) ---
# Use constants (ALL_CAPS) for variables read from config
MINECRAFT_INSTANCE_ID = os.environ.get("MINECRAFT_INSTANCE_ID")
AWS_REGION = os.environ.get("AWS_REGION")

if not MINECRAFT_INSTANCE_ID:
    print("❌ Error: MINECRAFT_INSTANCE_ID not found in environment or .env file.")
    sys.exit(1)
if not AWS_REGION:
    print("❌ Error: AWS_REGION not found in environment or .env file.")
    sys.exit(1)


def get_ec2_client(region_name: str):
    """Initializes and returns the Boto3 EC2 client."""
    # Boto3 automatically uses environment variables for credentials
    return boto3.client("ec2", region_name=region_name)


def handle_boto3_error(e: Exception, instance_id: str, region_name: str) -> None:
    """Prints detailed error information for common Boto3 exceptions."""
    print("--- 🛑 An error occurred ---")
    print(f"Error: {e}")
    if "UnauthorizedOperation" in str(e):
        print(
            "\n💡 **Troubleshooting Tip:** Check your IAM user/role permissions for 'ec2:StartInstances' and 'ec2:StopInstances'."
        )
    elif "InvalidInstanceID" in str(e):
        print(
            f"\n💡 **Troubleshooting Tip:** Double-check that '{instance_id}' is the correct Instance ID and is in the region '{region_name}'."
        )
    sys.exit(1)


def get_instance_state(ec2_client, instance_id: str) -> str | None:
    """Fetches the current state of the EC2 instance."""
    try:
        response = ec2_client.describe_instances(InstanceIds=[instance_id])
        reservations = response.get("Reservations", [])

        if not reservations or not reservations[0].get("Instances"):
            return None  # Instance ID not found

        return reservations[0]["Instances"][0]["State"]["Name"]
    except Exception as e:
        print(f"Error describing instance state: {e}")
        return None


def start_ec2_instance(instance_id: str, region_name: str) -> None:
    """
    Starts an EC2 instance given its ID and AWS region.
    """
    ec2_client = get_ec2_client(region_name)

    print(f"✅ Attempting to start instance: {instance_id} in region: {region_name}...")

    try:
        current_state = get_instance_state(ec2_client, instance_id)

        if current_state is None:
            print(f"❌ Error: Instance ID {instance_id} not found.")
            return

        print(f"Current state is: **{current_state}**")

        if current_state == "running":
            print(f"👍 Instance {instance_id} is already running. No action needed.")
            return
        elif current_state == "stopped":
            # Start the instance
            ec2_client.start_instances(InstanceIds=[instance_id])
            print(
                f"🚀 Successfully requested to START instance {instance_id}. Waiting for it to enter 'running' state..."
            )

            # Wait for the instance to be running
            waiter = ec2_client.get_waiter("instance_running")
            waiter.wait(InstanceIds=[instance_id])
            print(
                f"✅ Instance {instance_id} is now **running**! Your Minecraft server should be starting up."
            )
        elif current_state == "pending":
            print(
                f"⏳ Instance {instance_id} is already pending (starting). Waiting for it to enter 'running' state..."
            )
            waiter = ec2_client.get_waiter("instance_running")
            waiter.wait(InstanceIds=[instance_id])
            print(f"✅ Instance {instance_id} is now **running**!")
        else:
            print(
                f"⚠️ Instance {instance_id} is in state: {current_state}. Cannot start from this state."
            )

    except Exception as e:
        handle_boto3_error(e, instance_id, region_name)


def stop_ec2_instance(instance_id: str, region_name: str) -> None:
    """
    Stops an EC2 instance given its ID and AWS region.
    """
    ec2_client = get_ec2_client(region_name)

    print(f"🛑 Attempting to stop instance: {instance_id} in region: {region_name}...")

    try:
        current_state = get_instance_state(ec2_client, instance_id)

        if current_state is None:
            print(f"❌ Error: Instance ID {instance_id} not found.")
            return

        print(f"Current state is: **{current_state}**")

        if current_state == "stopped":
            print(f"👍 Instance {instance_id} is already stopped. No action needed.")
            return
        elif current_state == "running":
            # Stop the instance
            ec2_client.stop_instances(InstanceIds=[instance_id])
            print(
                f"💤 Successfully requested to STOP instance {instance_id}. Waiting for it to enter 'stopped' state..."
            )

            # Wait for the instance to be stopped
            waiter = ec2_client.get_waiter("instance_stopped")
            waiter.wait(InstanceIds=[instance_id])
            print(
                f"✅ Instance {instance_id} is now **stopped**! You are no longer being charged for this instance."
            )
        elif current_state == "stopping":
            print(
                f"⏳ Instance {instance_id} is already stopping. Waiting for it to enter 'stopped' state..."
            )
            waiter = ec2_client.get_waiter("instance_stopped")
            waiter.wait(InstanceIds=[instance_id])
            print(f"✅ Instance {instance_id} is now **stopped**!")
        else:
            print(
                f"⚠️ Instance {instance_id} is in state: {current_state}. Cannot stop from this state."
            )

    except Exception as e:
        handle_boto3_error(e, instance_id, region_name)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python script_name.py [start|stop]")
        sys.exit(1)

    action = sys.argv[1].lower()

    if action == "start":
        start_ec2_instance(MINECRAFT_INSTANCE_ID, AWS_REGION)
    elif action == "stop":
        stop_ec2_instance(MINECRAFT_INSTANCE_ID, AWS_REGION)
    else:
        print(f"❌ Invalid action: '{action}'. Use 'start' or 'stop'.")
        sys.exit(1)
