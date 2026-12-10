import { ConnectionType } from "graphql/types";
export { convertFieldsToInput, keepEmptySecrets } from "./utils";
export type { ConnectionForm, FieldForm } from "./utils";

import postgresql from "./postgresql";
import { ConnectionDefinition, convertFieldsToInput, FieldForm } from "./utils";
import custom from "./custom";
import s3 from "./s3";
import gcs from "./gcs";
import iaso from "./iaso";
import dhis2 from "./dhis2";

const Connections: { [key in ConnectionType]: ConnectionDefinition } = {
  [ConnectionType.Postgresql]: postgresql,
  [ConnectionType.Custom]: custom,
  [ConnectionType.S3]: s3,
  [ConnectionType.Gcs]: gcs,
  [ConnectionType.Iaso]: iaso,
  [ConnectionType.Dhis2]: dhis2,
};

export default Connections;

export function formToFieldsInput(
  type: ConnectionType,
  values: { [key: string]: any },
) {
  return type === ConnectionType.Custom
    ? (values.fields ?? []).map((field: FieldForm) => ({
        code: field.code,
        value: field.value,
        secret: Boolean(field.secret),
      }))
    : convertFieldsToInput(Connections[type], values);
}
