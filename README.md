# Min Renovasjon

Home Assistant integration for the Norwegian Min Renovasjon app.

## Installation (Recommended via HACS)

1. In Home Assistant, navigate to **HACS**.
2. Add a custom repository:
   - **URL**: `https://github.com/IDmedia/hass-min-renovasjon`
   - **Category**: Integration
3. Install the module as usual.
4. Restart Home Assistant.

## Configuration

1. Go to **Settings** > **Devices & Services**.
2. Add **Min Renovasjon** as an integration.
3. Follow the on-screen prompts to complete the setup.

Each address gets one sensor per waste type (fraction) collected there. The state is the number of days until the next collection. The attributes hold all collection dates (`CollectionDates`) and the next date (`next_collection`).

You can add more than one address.
